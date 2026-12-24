# Form and light: the animal as a scene

Status: Proposal (design round "agent toolbox 3", topic `form-and-light`, milestone
`agent-toolbox-3-design-2026-12-23`). Author-run probes. Nothing here is reviewed and no product code changed.

A stack knows more than a picture. It knows how far away each place was. From that follows which way each place
faces, what stands in front of what, and where a lamp would be mirrored. This note turns that into a few
primitives an agent can combine, and shows pictures made with them from stacks the owner already has.

Pictures, commands and sources: `experiments/agent-toolbox-3/form-and-light/` (`captions.txt`).

## 1. The idea in one paragraph

The engine already writes a depth page. A robust fit turns it into a **surface**. The surface gives each place a
**facing**. With a facing, light stops being brightness at x and y and becomes light **from a direction**. An
agent can then take the present light off, put a chosen lamp on with the animal's own shadows, let a shiny shell
mirror a chosen surrounding, or paint a highlight and be told where the lamp must stand. The last one leads back
to the camera: what is computed today can be captured tomorrow.

## 2. The primitives

Costs: instant / a region in under a second / a picture in seconds / a render / a retake. The honesty word
follows from what the primitive does to the pixels, and a chain carries the strongest word in it.

| Name | In, out | What it does to a picture | Cost | Word |
|---|---|---|---|---|
| `form` | Stack (its depth page), optional seams drawn by hand -> Fit (height, facing, trust, outline) | nothing by itself | a picture in seconds, once | none (a Field) |
| `facing` | Fit -> Field of directions | nothing by itself; a mask such as "faces left" is one comparison | instant | none |
| `reach` | Fit, direction -> Field 0..1 | says whether a place sees that direction or stands in shadow; its mean over the sky is shelter | a region in under a second | none |
| `gather` / `spread` | Field and Field -> Ball; Ball and Fit -> Field | collects any picture by facing into one small ball that can be looked at and edited, and lays it back | instant | mixed |
| `gain` | Field in stops, Mask -> Op | lighter or darker, colour kept | instant | tone |
| `shine` | surrounding (a small picture of all directions), skin law -> Layer | adds what a mirror-like skin would send to the lens | instant on the device; seconds in the probes | added |
| `states` | several Stacks of one pose -> Basis; weights -> picture | one weight a lamp gives a photograph that could have been taken; a weight that varies over the picture is a mixture | a retake, then instant | chosen (one weight), mixed (varying) |
| `split` | the pair crossed / open -> body light, mirror light | the glare and the body colour as two layers | a retake, then instant | chosen, mixed |
| `ask` | Field of wanted light, Fit -> a lamp note: zenith, azimuth, width | nothing; it writes what to move | instant | none |

Everything else is a short program:

- `even` = `gain(wanted - present)`, where `present` is the light of the picture averaged **within the outline**.
- `lamp(d)` = `gain(log(facing . d) + log(reach(d)))`. The shadow belongs to the animal, not to a brush.
- `rim` = `lamp` at zenith 80 and more, from two sides.
- `cling` (contact shadow, clefts) = `gain(shelter)`.
- `lathe a glow along the back` = `shine` with one soft light in the surrounding.
- `borrow the light of that picture` = `gather` there, `spread` here, `gain` by the difference.

Four rules made the pictures work. They belong inside the primitives, so that no agent has to find them again:

1. **Average within the outline and never across it.** Otherwise the black ground leaks into every edge.
2. **The outline comes from the contrast page, not from brightness.** The dark beetle is found whole that way.
3. **Captured fine structure carries the new light.** A smooth glow on a sharp shell looks like paint. The glow is
   multiplied by the fine light the picture already has.
4. **A surrounding has soft edges.** Hard panels fail (picture 9).

## 3. Compositions

### A. "I want even light without bright spots" (tone; picture 4, middle)

```
F  = form(stack)
p  = mean_within(log2(picture), F.outline, 144 px)
hot = max(mean_within(log2(picture), F.outline, 29 px) - p - 1, 0)      # the lamps' broad patches
out = gain(clamp(median(p) + 1 - p, -6, +5) - hot) * matte(F)
```

What goes wrong: a gain of 5 stops also lifts the glow round a claw and its noise. The matte must stand over a
share of the light beside it, not only over the ground. A place that clipped comes down as a grey patch with
false texture, since nothing was recorded there.

### B. "Low light from the left, like evening" (tone; picture 4, right)

```
out = even * gain(log2(lamp(zenith 74, azimuth 165, soft .2) + .05 * shelter))
```

What goes wrong: a wrong height throws a wrong shadow. On the green scarab the shadow of a leg falls on the wing
case, and nobody can say from this picture whether it should.

### C. "Give its shell the glow it has in the hand" (added; picture 3)

```
calm = picture * min(even, 1.3) on the shell     # as in A; it mostly takes the two patches down
sky  = soft_light(44, 165, 13 x 38) + .7 * soft_light(46, 12, 11 x 34)
out  = calm + shine(sky, law = skin_law(picture)) * 2^(.. fine light ..) * .02
```

`skin_law` is the colour by angle, read from the animal's own two reflections: green near 16 degrees, blue-green
near 26. Colours outside those two angles are drawn on along the same line, and that is a guess.

What goes wrong: where the old patch was, its texture stays visible as a dent. The agent must see that and mend
it. Too much power looks airbrushed at once.

### D. "I want a long reflection HERE" (nobody can do this today; picture 5)

```
S    = stroke painted by the person or the agent
need = mirror(facing(F)) on S                     # each cell names the direction its light comes from
lamp = ask(need)          -> "zenith 47, azimuth -15, about 23 degrees across"
show = calm + shine(lamp)                         # what that lamp does to the WHOLE shell, wanted or not
```

The stroke becomes a place for a lamp, and the picture shows the side effects before anybody moves anything. In
the probe only 27 % of the light from the lamp for a long flank stroke lay on the stroke. The rest is what the
owner would get as well. This is a **preview for the capture stage**: the agent shows it, the owner nods, the
lamp is moved, and the computed layer is replaced by captured light.

What goes wrong: a stroke over a bend asks for a very wide lamp (51 degrees for the neck). The honest answer is
then two strokes or a larger sheet, and `ask` should say so.

### E. "Show me ten lamps and let me choose" (chosen, after a retake; previewed today)

```
B   = states(stack under lamp 1 .. n)
out = B . [w1 .. wn]                    # one number a lamp: a photograph that could have been taken
out = B . [w1(x, y) ..]                 # lamp 1 for the wing case, lamp 3 for the head: mixed
fit = weights that bring B closest to picture C   # the computed wish, answered with captured light
```

The third line matters most. The agent composes freely with `shine`, then asks which real mixture comes nearest,
and shows how much of the wish was only computed.

### F. "Colour without glare, then give back a third of the glare" (chosen or mixed, needs a retake)

`body, mirror = split(crossed, open)`, then `out = body + .3 * mirror`. On a jewel beetle the colour IS a mirror
light, so crossing may turn it dull. That is untested here and is one of the first frames in section 6.

### G. Uses the list was not made for

- Sharpen only along the ridges: any Op with a Mask made from the bend of the form.
- A fog that deepens with height, a slow sweep of a lamp as a short film, a stereo pair.
- A dust brush that knows dust stands above the shell by its focus.
- "Find other places that face like this one": a selection by facing, for all six legs at once.

## 4. What the probes showed

All commands run in `experiments/agent-toolbox-3/form-and-light/`. Inputs: finished masters and depth pages of
other lanes, read only. One display transform for every arm of a picture. No timings are claimed.

| Question | Answer | Label |
|---|---|---|
| Does the depth page give a surface? | Yes by eye on five animals: legs, eyes, the ridge of a shield (`panels.py forms`, picture 7) | MEASURED by eye |
| Does the computed light fall where the lamps really shone? | Wing cases: area under the curve 0.983, rank correlation 0.667. Head to tail 0.832 / 0.441, left to right 0.942 / 0.577, moved 40 cells 0.626 / 0.181 (`check.py`, picture 2) | MEASURED |
| And where nothing was fitted? | The shield behind the head: 0.819 / 0.332. Left to right 0.786 / 0.266, moved 0.699 / 0.274, head to tail 0.380 / 0.022. Better than each control, but not by much | MEASURED |
| Does `even` do what it says? | The scarab's local light spans 4.0 stops from the 10th to the 90th percentile of the animal; after it 0.4 (`moved.py ggs 2.1 1.6 count`). The gain is built from the same smoothed light, so this shows that it is applied, not that it looks good | MEASURED |
| Is the ground exactly black? | Beetle: 0 of 1,079,168 pixels over 0 at 1/4 size, captured arm and quiet arm. Scarab: 0 of 2,669,488 in all three arms. Counted outside the form grown by 48 px; nearer than that the animal's own glow can remain | MEASURED |
| Does facing explain an animal's light? | Beetles st .35, p1 .34, gs .33 of the log light on held-out blocks; ggs .18 and gw .09 are no better than their controls (`panels.py balls`) | MEASURED, a partial failure |
| Can the stack itself give the fine relief? | No, see below | MEASURED |

**The test of the reflection.** Part of it is built in: the lamps' two directions were read from the same two
patches. The beetle is nearly symmetric, so left to right is a weak control. What was not built in: the bent
shape of the blue patch, green against blue, and a green line on the ridge in front of the wing case, which the
capture has too. Where it misses: the right patch comes out too broad and joined to the seam, and the left one
too yellow. There the surface is too smooth or bends in the wrong place.

**The fine relief.** The first picture read the fine structure as height, and it looked like a filter, since that
is a guess. The obvious cure is the stack's own depth on cells of 8 px. It was tried on 131 placed planes
(`relief.py`, `trueshell.py`, picture 6). Depth from the even planes and depth from the odd planes agree at 0.98
(moved control 0.11), with noise of 0.025 of a plane. **And it is still wrong.** It claims a median tilt of 12.6
degrees everywhere, which would tear every reflection apart, while the captured reflections hold together within
a lobe of about 6 degrees (round 2). Both halves repeat the same error. Its likely cause (ARGUED): a glint
focuses at the image of the lamp, not at the skin. The lesson is wider than this topic: agreement between halves
of a stack is no proof of depth on a shiny skin.

What would make the relief true: **a second and third lamp position**. Light that moves while the camera stands
still shows the tilt of each place directly. Placed planes at full size do not help, and shading under one lamp
cannot tell a dark spot from a slope.

**Other failures.** Hard-edged surroundings, a window and leaves look like paint (picture 9). A feeler threw a
striped shadow until the march took finer steps (picture 10); the same picture shows holes in the first beetle's
outline and eyes that lose their glow under `even`. A ball mixes facing with part of the body, so light carried
from one animal to another is only as good as the two skins are alike.

## 5. The three pictures worth the owner's eye

| Picture | Captured | Computed | In a product build |
|---|---|---|---|
| 4, the scarab in even light, then in low light | every pixel's colour and fine structure | a smooth gain on each place; no light added | the same light; the final colours would follow Develop's own tone curve, which was not used (UNVERIFIED) |
| 3, the jewel beetle, middle panel | pits, hairs, scratches, legs | the broad green to blue glow, its place and its colour | the same, with the word **added** on it |
| 5, a painted light names its lamp | the beetle | the light from the named lamp | this is a preview and is never exported as a photograph |

The middle panel of picture 3 is meant to pass for a photograph, so it must carry its word. The true version is
one captured set away.

## 6. From a preview to captured light

**What one more frame set changes.** Today `shine` guesses three things: the skin's law, the fine relief and how
the glow ends. A stack under the lamp's new place replaces all three. The weight stays the agent's choice, and
the word changes from added to **chosen**.

**The first four frames.** One plane, focused on the shoulders of a shiny beetle; camera and focus untouched.

| Frame | Light | Must show |
|---|---|---|
| 1 | lamp A alone | its patch, for reference |
| 2 | lamp B alone | the same for B |
| 3 | A and B | 1 + 2 = 3 within the noise. If not, lamps or pose drift and no sum of states can be trusted |
| 4 | A moved about 20 degrees | the patch lands within 15 degrees of the place `shine` predicts. If not, the surface is not good enough to name a lamp place |

A fifth and sixth frame, one lamp with the polariser crossed and open, answer composition F: how much of the
jewel colour survives crossing.

**Then the first set.** The broad light of a second lamp is smooth, so it may need far fewer planes than detail
does. A stack of every eighth plane (17 instead of 131) under the new lamp could give the light, and the full
stack the detail. That is ARGUED. The glints of the new lamp are sharp and would need all planes. It also costs
shutter actuations, so it is the owner's word each time.

## 7. What Strehl already has (read in the code)

- **The depth page.** `strehl-cli/src/merge_cmd/depth-guide.rs`, `write_map`; `STREHL_DEPTH_MAP=on` writes focus
  and contrast on cells of 8 merge px. Everything above starts there.
- **A sum of lighting groups.** `strehl-cli/src/session-lighting-fusion.rs` registers differently lit renders and
  averages them with **equal weight**, on merged planes before development. That is `states` with all weights
  equal: registration, a defocus gate and coverage exist. The weights, the difference and the separate layers are
  what is missing.
- **Ground and outline.** `strehl-edit/src/ground-key.rs` and `plate-outline.rs` work from brightness. The contrast
  page gives a dark animal whole and would help both.
- **Relief.** `strehl-edit/src/relief.rs` is a contrast tool on luminance. It knows no form.
- **Capture order.** `strehl-capture/src/program.rs`, `Entry`: warm-up, plane and sentinel. A light state would be
  one further entry, by hand ("move the lamp, then go on") as well as switched.
- A search of the crates for normal maps, height maps, cast shadows and relighting found only the ratio field of
  the lighting groups.

## 8. What the engine must expose

1. The depth page as a named Field of every stack, on by default and kept beside the master. Its height in pixels
   a plane is needed as well: 29.6 master px a plane was read from the discs of the newest beetle, and the other
   animals here use an ASSUMED scale.
2. `form` as a Fit computed once a stack, about 600 x 400 cells, small enough to send whole to an agent.
3. An Op on the device that takes a coarse Field, carries it to any rectangle and zoom inside the outline, and
   applies it as a gain or as an added layer in scene light, **before** Develop's tone curve.
4. `reach` and `shine` as two small shaders over the coarse height field, so a lamp follows the hand.
5. Weights, one a group or one a pixel, on the lighting groups that are summed today.
6. A stroke from the desktop as a Field, and a lamp note as an Ask that the capture page can show.

## 9. New and known

Known, found by search extracts and not read in full:

- Relighting along normals, matcaps and the lit sphere: Sloan et al. 2001. `gather` / `spread` is its inverse use.
- Painting light and solving for lamps: Schoeneman et al. 1993, Poulin et al. 1997, Pellacini et al. 2007 and
  Okabe et al. 2007, on known 3D scenes.
- Sums of lamp states: light stages, and the light editing built on them.
- Normals from moving lamps combined with macro focus: Brown et al., IJCV 2012.
- Crossed polarisers to separate glare: common practice in macro and copy work.
- Focus stacks with moving lamps: named in round 2 (Lewis 2023; two US patents). Read their claims before a product.

What this note adds is the join: a facing taken from the focus stack itself, in the same program as the picture,
and a painted wish that turns into a lamp place for the same rig. No earlier work with that whole loop is known
to the author. That is a statement about one short search and no claim to be first.

## 10. The hardest unknown

**How wrong the form may be before light on it looks false.** On matte skin the form is good enough today. On a
mirror a 5 degree error in facing moves the source by 10 degrees, and the stack's depth is biased exactly where the
skin is shiny. The four frames of section 6 measure this. If frame 4 misses, `shine` stays an artist's tool and
`ask` must not name a lamp place.

## 11. First step, visible in the owner's pictures within days

`even` on the scarab and one more finished stack, at the owner's export size, from the depth page that a render
already writes:

1. A default-off tool that reads the master and its depth page, writes the gain Field, and applies it before
   Develop. No render and no retake.
2. One slider, "even light", from 0 to 1, with the outline from the contrast page.
3. The owner compares it with his own picture. The legs of the scarab down to the claws, on a black ground, are
   the gain to look for. A dull, flat middle is the loss to look for.

The lamp direction follows as a second control on the same Field. `shine` and `ask` come after the four frames.
