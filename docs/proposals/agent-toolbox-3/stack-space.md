# Stack space: the planes as material

**Status:** Investigation. Prototypes only; no product code changed.
**Date:** 2026-12-23. **Topic 2** of the third design round on the agent toolbox.
**Ledger row:** `agent-toolbox-3-design-2026-12-23`.
**Pictures, scripts, programs:** `experiments/agent-toolbox-3/stack-space/`; sources and commands of every
picture in its `captions.txt`.

Labels: MEASURED, VERIFIED (read in code or in a source), DERIVED, ARGUED, UNVERIFIED.
A **plane** is one focus position. A **column** is what all planes say about one place. The **fold** is the
engine's merge. **Half-size px** are merge px: two finished px wide.

## 1. In short

A focus stack is more than the raw material of one sharp picture. It holds many pictures. This note gives the
agent six primitives to take them out, and shows what they did to the owner's own subjects:

- **Focus chosen after the capture.** The weevil's back stays sharp and its face dissolves, in the lens's own
  blur. Every photon is captured light. (`pictures/weevil-focus.jpg`)
- **One wing taken out from in front of the other.** The dragonfly's wings overlap. The planes were solved for
  two surfaces at once, and each wing now stands alone in most of the overlap, with faults that are shown.
  (`pictures/dragonfly-parted.jpg`)
- **Another point of view from the same capture.** The shipping program, unchanged, rendered the weevil from
  further away, from closer, from the left and from the right; a thing hidden behind a leg comes out.
  (`pictures/weevil-distance.jpg`, `weevil-distance-crops.jpg`, `weevil-stereo-cross-eyed.jpg`)

The first and the third can reach the owner's pictures soon. The second is the one that opens new ground, and
it is not finished.

## 2. The idea

A stacked picture is one answer to one question: at each place, which plane is sharpest? The planes hold
answers to many other questions. A stack of 150 planes is not 150 attempts at one photograph. It is a
measurement of how light converges in front of a lens, and a photograph is one way to cut through it.

Today the cut is fixed. The proposal is to hand it over: **a picture is a weave**. At every place, for every
size of detail and every colour, somebody says which planes give the light. The engine's evidence is one such
rule, and the best one for "everything sharp". A field of numbers is another. A wish in words becomes a rule.

Three things follow, and each was tried here on the owner's own captures:

1. **Focus becomes a field.** Sharp here, soft there, soft in the lens's own way, chosen after the capture.
2. **The lens becomes known.** The stack itself shows how a surface blurs with distance, well enough to
   predict one plane from another. So the planes can be explained, not only chosen from: two surfaces that
   lie one behind the other come apart.
3. **The point of view becomes free, a little.** Each plane may be moved or scaled by its depth before the
   fold. The fold then chooses in the new view, and no depth map is needed.

## 3. The primitives

Six. Everything in section 4 is made of them. Honesty words: **chosen** (captured light, only selected),
**mixed** (computed from several captured lights), **moved** (captured light at another place), **none** (a
measurement).

| Primitive | In, out | What it does to a picture | Needs | Cost | Word |
| --- | --- | --- | --- | --- | --- |
| `column(stack)` | Stack; Fields: first surface, second surface, how sure, width | nothing; it answers "what lies here, and at which depths?" | contrast per plane in small cells | one reading, kept | none |
| `weave(stack, along)` | Stack, Along; Layer | makes the picture the rule asks for | a weight per plane, place, level and colour inside the fold | a render; a window in about a second when it is kept | chosen |
| `each(stack, op)` | Stack, Op; Stack | works on every plane before the planes are mixed | the port of topic 9 (`light`) | with the render | the op's word |
| `bend(stack, shift, scale, about)` | Stack, two numbers; Stack | shows the subject from another side or another distance | nothing new: a placement file | a render | moved |
| `lens(stack)` | Stack; Fit | nothing; it tells how this capture blurs with depth | tiles of single planes | seconds | none |
| `unmix(stack, surfaces, lens)` | Stack, Fields, Fit; one Layer a surface | takes apart what lies one behind the other | sums kept a tile and spatial frequency | a window in seconds; a render | mixed |

And one inverse, `see(layers, surfaces, lens, plane)`: what this lens would have recorded of these layers at
that plane. It turns layers back into a stack. With it a thing drawn or taken from another capture gets the
blur of this lens at its depth (word: added or drawn, as the thing is).

### An Along is a small program

An **Along** says how much each plane counts at a place. Five words are enough, and they multiply:

| Word | Weight of plane z | Alone it gives |
| --- | --- | --- |
| `sharpest(p)` | the engine's evidence to the power p | today's picture |
| `at(S, t)` | a bell round the surface S, t planes deep | one curved sheet of focus |
| `least(q)`, `most(q)` | the plane's own light to a power, minus or plus | more fire (less glare failed) |
| `between(a, b)` | 1 inside, 0 outside | a slab: only the hairs, only the back |
| `by_scale(k, A, B)` | A for detail finer than level k, B for the rest | detail from one plane, light from another |

`S` is any Field: a number, the first surface, the second one, the first plus a wish, a mask somebody drew.
So `at(surface + 30, 3)` is "the light as it was 30 planes out of focus", and
`by_scale(3, sharpest(8) * at(surface, 8), at(surface - 30, 3))` is a glow made of captured light.

**A wish about focus is a curve, not a field.** The agent says how many planes of blur a thing at depth d
should show. The field follows from the column. One rule must be built in, or the result looks cut out: a
soft thing in front spreads over what is behind it, so the sheet has to take the front thing's plane for as
far as its blur reaches. The lens fit says how far that is.

**Several weaves share one reading.** The planes are read and split into bands once. Each further rule costs
its own sums. A sheet of six looks is not six renders.

## 4. Compositions

Each is an intent, the whole program, and what goes wrong. The names are the ones above; `render`, `add` and
`develop` are the ordinary ends of a program. The first seven were run as prototypes.

**A. "Hold the eye on his back and let the face go."** Run.

```
c    = column(stack)
want = blur(d) = max(0, abs(d - 152) - 12)          # planes of blur for a thing at depth d
S    = c.first + want, spread by lens(stack)        # the front thing's blur covers what is behind it
add(weave(stack, at(S, soft(S)) * where(want > 0) + sharpest() * where(want == 0)))
```
Wrong: depth must be right at outlines, or a soft edge has a sharp seam. On black ground there is no depth, so
it is filled from beside. A blur wider than the stack recorded cannot be chosen; the program must say so.

**B. "One reading, a focus pull."** Run. The same with six values of 152: six photographs from one pass over
the planes, or a film. Wrong: nothing new; the cost is six sets of sums.

**C. "Take away the wing in front."** Run. No step of today's Strehl does it, and none was found in the
documentation of the stacking programs searched.

```
c          = column(stack, window)                  # two peaks in each column: two surfaces
back, front = sort(c.first, c.second)               # the two peaks, by depth
far, near  = unmix(stack, [back, front], lens(stack))
add(far)                                            # or: add(near); or both, each developed its own way
```
Wrong: section 5. Even light has no depth, so somebody must say which wing the haze belongs to. Bright mirror
glints break the lens law. An opaque rib hides what is behind it, and nothing brings that back.

**D. "Look at it from closer, or from very far like a plate in an old book."** Run.

```
add(weave(bend(stack, scale = -2.5e-4), sharpest()))      # from closer; + from further away
```
Wrong: the view may move no further than the lens was wide. Three times as far, each scale becomes a streak
(shown). `lens(stack)` knows the limit, so the primitive should say when it is passed, and render all the same.

**E. "Give me two eyes."** Run. `bend(stack, shift = +0.2)` and `-0.2`, side by side. Wrong: hairs that cross
a glint may differ between the eyes.

**F. "More fire", or "less glare".** Run. The first is a look; the second failed (section 5).

```
skin  = weave(stack, at(c.first, 14) * sharpest(2) * least(3))
fire  = weave(stack, at(c.first, 14) * sharpest(2) * most(4))
add(mix(skin, fire, mask))                          # matte where the pits are, fire on the shoulder
```
A mirror glint spreads in a few planes and the skin beneath does not. Wrong: the choice is made per size of
detail, so where a bright core and its dark surroundings take different planes, a dark plug or ring appears.

**G. "Sharp skin in its own glow."** Run small. `by_scale(3, sharpest() * at(c.first, 6), at(c.first - 45, 3))`:
detail from the surface, coarse light from 45 planes away. Result on black: a modest coloured rim.

**H. "Each wing in its own light."** Not run. After C: `far` cooler and darker, `near` warm and thin, then
`see([far, near], surfaces, lens, plane = 85)`: the two put back in one photograph with real blur between them.
Wrong: all the faults of C, twice.

**I. "Put the drawn moon behind him, out of focus."** Not run. `see([moon], depth = 200, lens, plane = 99)` gives
the drawn thing this lens's disc at that depth, then it goes under the subject. Word: drawn.

## 5. What the probes showed

All prototype arms are at half size (4752 x 3168) unless said, in one display transform a subject. The bends
are full product renders. Pictures and commands: `captions.txt`.

**The prototype is close enough to the engine to be believed** (MEASURED, `control.py weevil`). Its plain fold
against the engine's own master: correlation 0.983 in the finest detail, 0.999 in 8 px detail, 1.000 in the
light. It is noisier on bare ground (1.99 against 0.30) because it has no noise gate.

**Refocus works.** On the weevil, back sharp, face sharp, and six positions between look like photographs. The
scales turn into soft discs of their own colours. In the native crops no cut line showed along the
leg in front of the back. A product build at full size would look the same or better: the light is selected,
nothing is computed. Small purple specks stand at the seam in "face in focus".

**The lens law can be read from the stack** (MEASURED, `lens.py`). One number, how fast the disc of blur grows
a plane, fitted by predicting one plane from another:

| Subject | Disc radius, half-size px a plane | Left unexplained | Control, wrong place |
| --- | --- | --- | --- |
| weevil | 0.428 | 7.6 % | 96.9 % |
| dragonfly | 0.434 | 16.9 % | 98.1 % |
| *Sternocera* | 0.851 | 27 % | 97.9 % |

The mirror-like beetle fits worst, and at 36 planes the unexplained share is 78 %: a glint is not a disc.

**Two surfaces come apart.** A made stack of two known layers first (MEASURED, `unmix.py`), correlation of
each solved layer with the true ones:

| Gap, planes | near with near | near with far | far with far | far with near |
| --- | --- | --- | --- | --- |
| 30 | 0.996 | 0.005 | 0.999 | 0.008 |
| 6 | 0.993 | 0.040 | 0.997 | 0.011 |
| 2 | 0.971 | 0.151 | 0.992 | 0.029 |

This control uses the same disc law to make and to solve the layers, so it proves the arithmetic, not the lens.

Then the dragonfly. Along a rib of one wing, how much stands out in each layer (MEASURED, `leak.py`, green,
light on the rib less the light beside it, median; the control is the same line moved 45 px):

| Rib of | in its own layer | in the other layer | control, own / other layer | left behind |
| --- | --- | --- | --- | --- |
| the far wing | 61.4 | 12.5 | -7.5 / -6.7 | about a fifth |
| the near wing | 255.0 | 27.3 | -16.7 / 2.4 | about a tenth |

What is good: each wing can be read alone; the far wing's ribs run on where the near wing covered them. In
one place the engine loses the near wing's veins in a green smear beside the bright cyan cells, and the solve
shows them (crop 1360,1250). What is bad, all visible in the crops:

- bright glints leave rings and coloured halos in both layers;
- the near wing has dark holes where the far wing is brightest;
- the haze was given to the near wing by a rule: its light beside the overlap is carried in. That is a guess;
- outside the overlap the light is the engine's, and the ground where a wing was taken away is a flat field.
  That part is drawn, not captured.

It is a study, not a print. The prototype solves tile by tile; a build with an occlusion term and a glint rule
would look better, and how much better is UNVERIFIED.

**Bends are finished quality today** (MEASURED: candidate 24's command line, no code changed, only the map). With
2.5e-4 a plane over 199 planes, front and back change size against each other by 5 %. At native size the
detail holds, and the claw behind the leg moves out from it. The engine also enlarges every render until all
planes cover the frame (0.962 to 0.986 here). The first comparison took that for parallax. The pictures shown
have it removed.

**The limit is the lens's width** (DERIVED, and seen). At the long edge of the frame a scale of 2.5e-4 moves a
plane by 0.59 half-size px, near the disc's own growth of 0.43. At 8e-4 it is 1.9, and the picture breaks
into streaks. Holding each place within 5 planes of its surface removes the ghosts and most of the smear, not
the streaks (`weevil-too-far.jpg`).

**Fire works as a look; less glare does not, yet.** On the *Sternocera*, `most` turns every pit's glint into a
soft jewel (`sternocera-glare-to-fire.jpg`): attractive at whole-picture size, blurred and with a few black
holes at native size. `least` was meant to give a matte skin. It does not: beside the engine's picture it is
no less shiny, and it leaves dark red plugs in the middle of the brightest glints. It only cleans the
prototype's own spill. A true matte needs crossed light or a second capture, not another choice of planes.

**The glow is modest.** Coarse light from 45 planes behind gives a thin coloured rim on black, no more
(`weevil-own-glow.jpg`).

## 6. What Strehl already has

- **The weave, with one rule built in** (VERIFIED). `crates/strehl-core/src/pyramid.rs`: `select_weight`,
  `add_frame_with_gain`; on the card `crates/strehl-gpu/src/fold.wgsl`.
- **A weight from a depth field, already written.** `crates/strehl-core/src/pyramid-depth-guide.rs`:
  `DepthGuide::from_cells`, `multiply`, `with_uncertainty`: a bell round a per-place depth at every level.
  `STREHL_FUSION=depth|prior|surface` turns it on, for the measured depth only. It needs a door, not a design.
- **Two surfaces a cell, with how sure each is.** `merge_cmd/surface-depth.rs`. Its result stays inside.
- **Depth as a file.** `STREHL_DEPTH_MAP=on`: focus in plane numbers and peak contrast, 594 x 396 cells.
- **A bend, unadvertised.** `STREHL_WARPMAP` reads a text file with one similarity a plane.
- **A slab, by region.** `merge_cmd/region-repair.rs`: a mask and a range of planes, folded again.
- **The lens fit has no counterpart.** `optical-restore.rs` measures the finished picture's softness in the
  plane of focus, not the disc out of it.

## 7. What the engine must expose

1. **Weights from outside, at every level and colour group**, with the plane's own evidence and its own
   low-passed light readable inside the rule. Topic 9 has built the first half (`vote`, `share`). `least`
   and `most` need the second: `lit(here)`.
2. **Several rules in one pass**, each with its own sums.
3. **A solving fold**: a program's own accumulators and a `finish(here, sums)` that runs once at the end.
   `unmix` adds five numbers a frequency for two surfaces and never holds the stack, so it keeps the rule
   that no aligned volume is made. It needs a transform of small tiles on the card.
4. **A second reading that knows the first**: ask, then weave. A kept window of placed planes makes this
   instant for a region.
5. **The column as a public result**: both surfaces, both strengths, the width; not one winner.
6. **Restoration and glints that obey the rule.** Both assume an all-sharp picture. On a soft region they
   must stay out (topic 9 met the same).
7. **A placement a plane as a field** for bends that are not similarities.

## 8. New and known

Searched on the open web; "known" names the source read, and nothing here claims to be the first of its kind.

- *Focus as a field from a focal stack:* known. Jacobs, Baek, Levoy, "Focal stack compositing for depth of
  field control", Stanford CSTR 2012-1: any wished defocus map, with the rule for the soft edge in front
  (their "halo-free" surface). Agarwala et al. 2004, "Interactive digital photomontage", chose planes by eye.
- *Two transparent layers from focus:* known in principle. Schechner, Kiryati, Basri, IJCV 39, 2000, from two
  pictures. Levoy et al. 2006 unmixed a volume with a microscope's focal stack and light that is never negative.
- *Layers with occlusion:* Hasinoff and Kutulakos, ICCV 2007. Thin things as mattes from a focal stack: a CVPR
  2017 paper on matting and depth of thin structures (abstract only).
- *Views without depth:* Levin and Durand, CVPR 2010. In stacking programs: Zerene Stacker shifts frames for
  stereo and rocking (its documentation speaks of shifts only, not of a scale by depth). Forum practice: at
  high magnification, leave the scale correction off to get a parallel view.
- *Not found in any stacking program's documentation searched here (Zerene, Helicon):* a focus field with the
  lens's own blur, two layers unmixed, or a rule by scale. Absence from a search is not a proof.
- *New here as a design:* one small set of words for all of these inside a noise-aware fold; the wish as a
  curve of blur against depth; the lens law read from the stack itself; the solve as a fold.

## 9. Hardest unknown, first step

**Hardest unknown: light that no plane can place.** Even haze looks the same in every plane, so the stack
cannot say which surface it belongs to. A mirror glint fills only a part of the lens and drifts, so the disc
law is wrong for exactly the brightest light. And an opaque thing blocks light instead of adding its own. The
next probe is one solve with an occlusion term and with glints lifted out first, on the same overlap, judged
by the rings beside the cyan cells and by the leak table above.

**First step, days: `bend` and refocus.** Both need no new mathematics.

1. `bend`: write the map, render, and print the lens limit and the enlargement. `bend.py` does the first part
   with the shipping program now. Three views and a stereo pair of any kept stack can be made at once.
2. Refocus: feed a chosen surface to the weight that `DepthGuide` already multiplies, or run
   `programs/focus.wgsl` in topic 9's port with the two fields that `fields.py` writes. Keep restoration and
   the glint layer off where blur was asked for. The picture that decides: `weevil-focus.jpg` again, at full
   size, from the engine.

Then the column as a public result, then `least` and `most`, then the solving fold.
