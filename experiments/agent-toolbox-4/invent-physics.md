# Techniques from light, material and depth

**Summary.** Two techniques were built in plain Python on real masters and real planes. **Two lights:** the
harsh and the crossed capture of one beetle were taken apart into *mirror light* and *matte light*, scaled by
the animal's own eyes and foot pads. The mirror light alone is a picture that no polariser gives, and most
dust is missing from it, since dust is matte. From the same share a finder took off thousands of crumbs with
no place typed; pits stay. **Bent mirrors:** followed through focus, the glint of a pit is a line, and past
focus a line at right angles to it. That gives the pit's two bends and, from how the glint walks, which way
its facet faces, where relief from depth had failed. Both have known faults, shown below. Two ideas failed.
The design needs two new field names, one argument for alternating lamps, and no new call.

Pictures: [the two lights](invent-physics/two-lights-2400.jpg), [mirror light
alone](invent-physics/mirror-light-2400.jpg), [crumbs taken off](invent-physics/crumbs-off-2400.jpg), [four
places at full size, two of them wrong](invent-physics/two-lights-full-size.jpg), [bent
mirrors](invent-physics/bent-mirrors-2400.jpg), frames of the two films ([dial](invent-physics/dial-frames.jpg),
[glints](invent-physics/bent-mirrors-frames.jpg)). Films: `dial.mp4` (2.6 MB) and `bent-mirrors.mp4` (1.6 MB) in
`G:\strehl-work\tb4-invent-physics\out\`. Programs and all figures: `invent-physics/code/`, `checks.txt`.

## 1. Demonstration one: two lights taken apart

Cyphogastra, the harsh and the crossed master, laid on each other by the fit that its developing agent had
measured. Light that bounces once off a mirror keeps its polarisation, and the crossed filter stops it. Light
that wanders inside chalk, wax or horn loses it. So `harsh = mirror + k x crossed`, and `k` can be read
wherever the animal is only matte.

- **The animal carries its own test chart.** Crossed over harsh at the left eye, the right eye and a foot pad:
  red 2.87, 2.95, 2.92; green 2.80, 2.88, 2.82 (MEASURED). Blue does not agree: 2.22, 1.93, 2.49. Those parts
  hold little blue. So blue is the weak channel, and dark matte parts keep a violet tint.
- **The dial.** Between the two captures it does what turning the polariser does (Malus's law). To the left of
  the harsh capture lies a picture that no filter reaches: matte light taken away. The harsh pass's own angle is
  in no record, so the dial has no degrees on it.
- **Crumbs.** A thing on shield or wing case is a crumb when it is matte *and* lighter in crossed light than the
  skin round it. The second half was added after the first version had filled the pits: their floors are lit
  only by light that bounced twice, so they look matte too. 9,214 things, 3,565 of them over 30 px; matte light
  taken off on 4.0 % of the animal, and 3.0 % of the animal filled from near by, which is *drawn* (MEASURED).
- **How good is the finder?** 48 found things of over 30 px, drawn by chance, looked at by its author
  ([sheet](invent-physics/crumbs-48.jpg)): about 36 are crumbs or film, 4 are the animal's orange skin in the
  seam, the rest are bright facets by pits. ARGUED, one pair of eyes, not blind.
- **It does not beat a simple measure on the typed places.** Against the places another agent had filled by
  hand, pixel by pixel, the matte share scores 0.70, plain greyness 0.71, brightness 0.63; the same places
  moved aside, 0.45, 0.57, 0.49 (area under the curve, MEASURED, before the second half was added). Those places
  were typed wide and hold scratches and films, which shine. 21 of 42 have a matte core, 6 when moved aside.
- **The control.** With the crossed capture moved by 24 px the crumbs stay as bright as before (1.14 times the skin
  beside them, 1.16 in the harsh capture). In place they fall to 0.44 (MEASURED). The crumbs were picked with
  the captures in place, which flatters the last figure.

**Wrong in it, at full size.** Under an opaque fibre the mirror light has a dark hole: the shell there was never
seen. Clear film and scratches shine, so they stay. The large deposit only turns grey. Orange skin in the seam
is taken for dust. *Mirror light* is a short name: the metal also turns some light by its angle, and that part
lands in the matte picture. ARGUED: this is why the shell shows a second colour there, violet where it is rose.

**Past the earlier rounds.** Round three named `split` and listed the capture it needed. Nobody had done it. New
here: the scale from the animal's own parts, the picture beyond the filter, and the crumbs.

## 2. Demonstration two: pits are bent mirrors

Black jewel beetle, one kept window, 131 placed planes, half size. Round three found that fine relief from focus
is wrong on a shiny shell, since a glint focuses at the lamp's image and not at the skin. Here that error is
the signal.

A pit's wall bends more one way than the other. A bent mirror with two radii has two focal lines, at right
angles, at two depths. So the spread of a glint, as a 2 x 2 table, must turn over as focus passes.

| Asked of 56 lone, clean glints | Answer (MEASURED, `t3.py`, `p3.py`) |
| --- | --- |
| Distance between the two focal lines | 0.6, 1.7 and 3.6 planes at the 10th, 50th and 90th percentile |
| Odd planes against even planes | r = 0.999 for both numbers |
| Planes 3 to 7 from focus against planes 8 to 14 | r = 0.96 and 0.96, slopes 1.09 and 1.21 |
| The same against another glint | r = -0.09 and -0.16 |
| Where the middle of the glint walks, near planes against far ones | r = 0.94 and 0.97; another glint -0.08 and 0.07 |

- **The walk says which way a facet faces.** It tells which side of the lens the light went through. The spread
  among glints is 0.09 of the lens's radius. All glints share almost no walk (0.01, 0.02), so placement does
  not fake it. That it *is* the facing is ARGUED: nobody tilted a known mirror.
- **Wrong in it.** From planes on one side of focus alone the two lines do not come out (r = 0.14 and 0.36), as a
  disc is often long for a second reason: the glint fills the lens unevenly (a quarter of the disc, at the
  median). A round dent lit from the side also gives two lines; those would all lie alike, and here they follow
  the walls. No radius in micrometres: the height of a plane is not known for this stack. Glints that touch are
  left out: 56 of 239 passed.

## 3. Tried, and it failed

- **Glints that twinkle as the view moves across the lens.** The hope was that a blurred disc shows a glint from
  each side of the lens. It does, but most discs are filled nearly evenly, so little would twinkle. The lamp is
  too broad. It wants a small bare lamp.
- **Bends from two depth files.** Harsh focus less crossed focus should be the depth of the lamp's image. On cells
  of 16 px it is not: the largest differences sit on plain dark skin and along the seam (`p1.py`, by eye). Section
  2 needs the planes, not the depth file.

## 4. Seventeen inventions, ranked

*New?* gives what the search found. "Not found" means not in the first page of one search and no more.

| | Invention, in one sentence | What of Strehl makes it possible | New? | Tonight | How it fails |
| --- | --- | --- | --- | --- | --- |
| 1 | **Mirror light and matte light as two layers**, scaled by the animal's own matte parts, with a dial past what a filter reaches | Two stacks laid on each other; the fit misses 143 blocks by 0.08 and 0.16 px rms | Two-shot subtraction is old (s1), and splitting by polariser too (s2). A dial past the filter in a stacker: not found | Real, one beetle | Opaque dirt leaves holes; metal leaks into matte; animal moved |
| 2 | **Crumbs found by how they send light back** | The same pair | Cross-polarised light finds defects on film (s1). On a specimen: not found | Real, with false alarms | Matte skin, scales, hair. Useless on a moth |
| 3 | **Bent mirrors:** two radii and their directions from one glint through focus | Placed planes, kept | That highlights lie behind a dome and before a dent is known (Blake 1985, s3), two focal lines for clear objects too (s4). For glints in a stack: not found | Real, 56 glints | Crowded glints; side light |
| 4 | **Glints that say which way they face** | The same | Ray direction from two focus positions is known (s5), normals from highlights with special cameras (s6). From a stack's glints: not found | Repeats; no truth yet | The lens sees only a few degrees |
| 5 | **One stack, two lights:** every second plane under the other lamp or crossed | Planes closer than detail needs; lamps on plugs | Interleaved light with varied focus is claimed in a patent of 2015 (US 9100581, s7). *Have it read before building* | Only its premise, section 5 | Lamp drift, half the light in each |
| 6 | **A wing as real glass:** two grounds, black and grey, give what the wing lets through | Same rig, same planes | Two-ground matting: Smith and Blinn 1996 (s8). On a stack: not found | Idea | The far wing, folds, a ground too near |
| 7 | **The stack tells its own step:** leave planes out and see what is lost | Kept planes | Adaptive stacks from a first sweep exist (s9) | Measured, two beetles | Says nothing of planes never shot |
| 8 | **The metal's second colour:** the hue that only crossed light shows, laid into the dark bands | The pair | Jewel beetles' colour is known to depend on polarisation (s10). As a layer: not found | Seen in panel three | May be read as the beetle's colour |
| 9 | **Lines or stars:** choose for each pit its first or its second focal line | 3, and a rule's `vote` | UNVERIFIED | Planes known, not made | A seam round each glint |
| 10 | **The veil explained away:** each glint's known disc taken off the dark skin behind it, plane by plane, before the merge | The lens fit of round three | Deconvolved stacks are old in microscopy (s11) | Idea | 27 % of light unexplained on this beetle |
| 11 | **The black ground measures the lens:** all light on it is glare, so it gives the glare on the animal | A ground that is truly black | Glare from a black part of the picture is in a patent (s12) | Idea | Dust and fibres on the cloth |
| 12 | **The finest true detail at each place,** as a map in micrometres that sharpening and print size obey | Halves of odd and even planes | Known in microscopy as ring correlation, UNVERIFIED for photographs (s13) | Halves exist inside the restoration | Both halves repeat one error |
| 13 | **The animal's eye as a lamp meter:** old stacks say where their lamps stood | Full-size glints | Human eyes: Nishino and Nayar 2004 (s14). Insects: not found | Idea | Faceted or matte eyes, as on this beetle |
| 14 | **Crumb or scratch, by height:** a crumb focuses above the skin | Planes, true colour | UNVERIFIED | Idea | Crumbs thinner than a step |
| 15 | **Hairs and their mirror images told apart:** the image lies as far behind the shell as the hair stands before it | Planes | UNVERIFIED | Idea | Rough shell |
| 16 | **Slope of dark skin from three turns of the polariser** | A person who turns it | Shape from polarisation is an old field, UNVERIFIED here | Idea | Metal breaks its law |
| 17 | **Twinkle** | Planes | UNVERIFIED | **Failed**, section 3 | Broad lamp |

**Search words.** s1 cross and parallel polarised subtraction, dust; s2 virtual polariser after capture; s3 highlight focus depth,
curvature; s4 astigmatism, two line foci, mirror; s5 light field moment imaging, two defocused images; s6
highlight centroid, defocus, normals; s7 two illuminations, one focus stack, alternate; s8 insect wing, two backgrounds, matting; s9 next best
plane, adaptive stacking; s10 crossed polarisers, *Chrysochroa* elytra; s11 focal stack, deconvolution,
opaque; s12 glare kernel from black background; s13 local resolution, noise floor; s14 corneal imaging,
insect eye. Papers were read as search extracts, not in full.

## 5. The best five against the design

| | Calls as written | Missing | A trial that can fail |
| --- | --- | --- | --- |
| 1 | `stack(['harsh', 'crossed'])`, `layer` | Two field names, `mirror` and `matte` | A shiny animal beside a white card and a steel ball: the card goes out in `mirror`, the ball in `matte`, each to a twentieth |
| 2 | `dust-list` on the shelf | It may read `matte` | A second beetle, 100 found things judged by an eye that did not write it: nine of ten are dirt, no hair or pit lost |
| 3, 4 | `w.planes`, a shelf tool | Nothing | A steel ball of known size, then tilted by 2 degrees: radius and tilt come back to a tenth |
| 5 | `ask`, `S.passes`, `fold(S, mix=...)` | One argument: `stack('moss', lamps=['harsh', 'crossed'])` deals alternating planes out as two passes | One stack with alternating lamps against two whole stacks: no place loses more than a tenth of its fine detail |
| 6 | `ask`, `stack([...])` | Nothing | Lay the wing on a printed line sheet by sum, and shoot it on that sheet: they agree within the noise |

**The premise of number five** (MEASURED, `p2.py`, half size, one window an animal). What every second plane
keeps of the finest detail, in the tenth of cells that lose most: 92 % on the black beetle, 99 % on the
green scarab. Every third: 84 and 95 %. So the scarab could have carried two lights at no loss worth naming. The
price is noise: half as many planes share each place. And with alternating lamps the odd and even halves
differ in light, so the restoration must split each light by itself.

## 6. Exact changes for the final author

Against the text of 793 lines, which grew while this was written. It now has `stack` of several captures and `mix`.

1. **Section 6, the table,** a row after `outline`, `depth`: "| `mirror`, `matte` | with a crossed pass of the same pose: light
   that bounced once, and light that wandered in the material | more shine or less; crumbs taken out of `matte`
   | P3 | P3 |".
2. **Section 9, after "The mix that you like best",** a new paragraph: "**The same pair can be taken apart.** `field(S,
   'mirror')` is the shine alone, `field(S, 'matte')` the rest, scaled by the animal's own eyes and foot pads. Either
   is a layer with one handle, also past what any polariser can do. So on a shiny animal a crossed pass is
   worth an `ask`: a turn of a filter and a second stack."
3. **Section 9, after "A pass can be a lamp",** add: "One capture can hold two passes: `stack('moss', lamps=['harsh',
   'crossed'])` deals out planes that were shot in turn under two lights. *Untried*; a kept window shows first
   whether half the planes are enough, and a patent (US 9100581) must be read first."
4. **Section 14,** replace "No finder tells dirt from animal by itself": "Under one light no finder tells dirt from
   animal. Two lights tell matte from mirror: about three of four things so found were dirt, the rest animal."
5. **Section 14,** after "Fine relief computed from the depth is wrong on a shiny shell": "But a single glint, followed
   through its planes, says how its pit is bent."
6. **Section 11, marks:** what the two lights take off is *mixed*; what is laid into a hole is *drawn*.
7. *To make room* (about ten lines come in): in section 9 cut "Three shots by hand once showed a beetle far too dark; it
   gained five times the light" and "The claw taught it".

**The change to fight for: `mirror` and `matte` as names of a field.** Two words, no call. They give the owner's
glints a dial of their own, and every mask, dust finder and look on a shiny animal a true measure of what is
metal and what is not.

## 7. Doubts

- One pair, one beetle, one lamp. On a moth or a bee nearly all light is matte, and technique one has little to say.
- Both masters carry switches that are not cleared, and both were restored for the lens's blur, each by itself. A
  ring at a hard edge may differ between them and show in the difference.
- The `mirror` picture carries the noise of two captures. In the darkest skin that was not measured.
- The crossed stack costs as many shots as the first. Whether every second plane of it would do was not tried here.
- Whether the owner likes the mirror light alone is his to say. No number here speaks of beauty.
