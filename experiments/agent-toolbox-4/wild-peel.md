# Lane W2: more than one surface at a pixel

**Summary.** Every stacker gives one answer a pixel. Where two transparent wings cross, a stack holds two,
and the evidence of focus along the planes has two peaks. A merge of one window now returns each wing by
itself. In the test with a known answer, real planes of one wing were added to real planes of the other, 26
planes apart, and parted again. Merged the usual way, the picture of the upper wing holds 85 to 108 % of the
lower one's detail; peeled, it holds 0 to 5 % of all detail up to a size of 16 px, 24 % at 16 to 32 and 43 %
at 32 to 64 (MEASURED). On the real crossing the lower wing's veins, cross veins and flakes come out from
under the upper one, at full size. **Weak:** bright mirrors leave dark spots and coloured halos, and smooth
light cannot be told apart at all. The idea is not new (2000); this use of it was not found. The butterfly's
hair was not tried: its fill may start only with 40 GB of memory free, and the PC did not have them.

![The two wings, together and apart](wild-peel/peel-wings.jpg)

For the owner's telephone, in `wild-peel/`: `peel-wings.jpg`, `known-answer.jpg`, `section.jpg`,
`film-frames.jpg`, `against-planes.jpg`; the film is `G:\strehl-work\tb4-wild-peel\out\peel.mp4` (22 s, 4.6
MB).

## The flagship: `peel`

**What it is.** Plane *k* sees the upper wing blurred by its distance from *k*, plus the lower wing blurred
by its own distance, plus noise. Light adds. In a small tile, at each spatial frequency, 151 planes give a
few dozen equations in two unknowns. The solver (`code/peel2.py`, 86 lines) adds three things to least
squares: light is never negative; what the blur cannot explain is held down and not fitted; the strength of
each surface at each size is learnt from its first answer. Five sizes of tile serve five sizes of blur.

**It needs three things, and takes all but the outlines from the stack itself:**

1. *The lens's blur.* Where one wing stands alone, each plane is compared with the sharpest one
   (`code/measure_blur.py`, 442 tiles). No model of the lens is assumed.
2. *Two surfaces.* Smooth sheets through the peaks of sharpness. Under the upper wing the second peak
   drowns, so each tile is asked at which depth a second surface would explain most of what the first leaves
   (`code/second.py`): 255 tiles answered. The wings' outlines were typed by hand from looking.
3. *Planes placed to a fraction of a pixel.* One fill with the window program, 151 planes, 11.9 GB kept.

### The known answer

A place of 512 x 512 px where the lower wing stands alone, and one where the upper does, summed plane by
plane at five gaps. Real blur, noise and glints. The truth is the engine's own merge of each place before
the sum. "Left over" is the share of the other wing in the answer for the upper wing, at one size of detail
(green, robust fit):

| Gap | One plane at the surface: 4 to 8 px | 8 to 16 | 16 to 32 | 32 to 64 | Peeled: 4 to 8 px | 8 to 16 | 16 to 32 | 32 to 64 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 34 planes | 0.02 | 0.20 | 0.67 | 0.92 | 0.03 | 0.00 | 0.17 | 0.39 |
| 26 | 0.10 | 0.42 | 0.82 | 0.98 | 0.01 | 0.05 | 0.24 | 0.43 |
| 19 | 0.26 | 0.64 | 0.92 | 1.02 | 0.02 | 0.13 | 0.32 | 0.47 |
| 14 | 0.45 | 0.79 | 0.98 | 1.04 | 0.07 | 0.21 | 0.38 | 0.49 |
| 11 | 0.59 | 0.87 | 1.01 | 1.05 | 0.11 | 0.26 | 0.42 | 0.50 |

MEASURED, `wild-peel/known2.json`. Sizes are the widths (sigma) of the filters that cut the band. 0.5 is an
even split: there the planes decide nothing.

- **Below 4 px one good plane does as well.** Blur alone parts fine detail. The solver earns its keep from 4
  px up. So half the use is one plane chosen for each surface.
- **It costs likeness to the lower wing.** At 4 to 16 px and a gap of 26 the peeled lower wing is like the
  truth at 0.87 and 0.91, one plane at 0.93 and 0.96. The upper, dimmer one gains: 0.75 and 0.51 against
  0.66 and 0.34.
- **"The usual way"** is a contrast-weighted merge in Python, not the engine's.
- **Its blind side.** The depths were known, not found, and the blur had been read partly in the same two
  places. Read elsewhere only, the figures stay within 0.01. With both surfaces misplaced by two planes they
  stay within 0.03, by four within 0.04, but likeness at the finest size then falls from 0.92 to 0.73
  (MEASURED, `known3.json`).

![The known answer](wild-peel/known-answer.jpg)

### The real wings

Window of 1024 x 2560 px, upper wing near plane 105, lower from 75 to 95, so the gap runs from 33 to under
10. In the picture, at full size: the upper wing with its torn end, its net of veins and almost nothing
shining through; the lower with the two brown veins of its leading edge, the cross veins between them, and
flakes that nobody could have given to a wing in the merge. Captured planes 81, 87 and 93 show the same
veins and flakes at the same places (VERIFIED by eye, `against-planes.jpg`).

No truth exists there, so nine planes were hidden, the wings were peeled from the other 142, and the hidden
planes foretold (384 x 512 px, MEASURED, `heldout.json`; 1 is perfect):

| Hidden plane | Two surfaces | Upper only | Lower only |
| --- | --- | --- | --- |
| 89 | 0.85 | 0.75 | 0.72 |
| 93 | 0.86 | 0.84 | 0.56 |
| 97 | 0.89 | 0.91 | 0.40 |

One surface foretells only near its own depth. At plane 97, near the upper wing, it is a little the better.

**Where it is weak.** *(a)* A mirror fills only part of the lens, and bends light: its sharpest plane can
lie 60 planes from its wing. The solver puts dark spots with coloured rims in the lower wing under the upper
wing's glints, and halos round them in the upper. The owner prizes the glints: this is the first thing to
mend. *(b)* Smooth light. A veil wider than about 50 px could be either wing's (DERIVED from the table). It
is left out of both, so "upper + lower" is darker than the merge. *(c)* Under the bright blue sheet it
fails: blue discs stay in the upper wing (top of the film's fourth picture). *(d)* Near the base the wings
are under 10 planes apart, and faint brown ghosts of the lower veins stay in the upper. *(e)* Only light
that adds is modelled. An opaque vein also hides, and that is not.

## The smaller thing: a section, and what the wings say of the lens

`section.jpg` is a cut through both wings, from focus alone: the wing's folds, the step where the second
wing begins, the lower one climbing beneath. The lean of the streaks at glints is the way that mirror throws
the light (ARGUED). Up is towards the higher plane.

**The lens blurs differently on its two sides of focus.** Transfer left at 12 planes from focus:

| Detail repeats every | 32 px | 24 | 16 | 10 | 7 |
| --- | --- | --- | --- | --- | --- |
| planes above the surface: lower wing, upper wing | 0.56, 0.49 | 0.37, 0.33 | 0.17, 0.16 | 0.02, 0.01 | -0.01, -0.02 |
| planes below: lower wing, upper wing | 0.69, 0.77 | 0.49, 0.58 | 0.08, 0.18 | -0.15, -0.13 | 0.05, 0.04 |

MEASURED. Two wings, one answer: soft discs on one side, hard rings on the other. That is what spherical
aberration does (ARGUED). One plane alone may therefore tell on which side of focus a thing lies. For lane
W1: this table is in `out/blur.npz`, and a disc of one size fits neither side.

## Ten that go further, ranked

Prior art: web searches; read are search summaries only, no full paper. "Not found" says no more than that.

| | Invention | Prior art | Real tonight |
| --- | --- | --- | --- |
| 1 | **A master with surfaces.** A place holds a list: light, depth, trust, for each surface. Looks, masks and labels ask for "the lower wing". | Deep EXR images hold many samples a pixel, from renderers; from photographs not found ("deep OpenEXR focal stack") | One window |
| 2 | **The comb.** Each bristle a line with its depth, taken off, thinned or coloured; the skin under it from planes that saw round it | Thin things matted from a focal stack: Liu 2017; thin occluders by defocus: Joshi 2009. As an edit: not found | Not tried |
| 3 | **Whole wings, each with its vein map,** left against right, though they were pinned crossed | Tools map one free wing (WingSegment 2024). Parting crossed wings: not found | Two parts of wings |
| 4 | **The lamp as a third surface.** A glint is sharp where the lamp's image lies, not where the skin does. Peel that image off: the skin without its lamp, from one light | Virtual images and curvature are old in vision; by focus: not found. Lane J has pits as mirrors | Peaks 60 planes away |
| 5 | **Through the glass of the drawer.** Dust, scratches and reflections on glass or amber are one surface, the animal another | The 2000 paper parts a reflecting glass from its scene. For specimens: not found | The same code |
| 6 | **"Which side of focus am I?"** One exposure tells the rig which way to go and how far | Blur differing with the sign of defocus is textbook; for a rail: not found | The table above |
| 7 | **A ground that is a surface.** Card, pin and fluff far behind, peeled off by depth and not by darkness | Keying by depth is common; by two-surface merge: UNVERIFIED | The same code |
| 8 | **True separation in glass.** Each surface printed on its own sheet, the sheets as far apart as measured | Layered prints on glass exist (UNVERIFIED); from measured surfaces: not looked | Needs a scale |
| 9 | **The section as a tool.** Drag a line over the animal and see its profile and all that lies under it | Sections are daily bread in confocal work; in a stacker: UNVERIFIED | `section.jpg` |
| 10 | **Ask for the light that decides.** Where trust is low the agent asks for one more pass: a black card between the wings, or the lens wider open. More planes would not help (DERIVED) | Next best view is a field; for this: UNVERIFIED | The trust map |

**Prior art of the flagship:** Schechner, Kiryati and Basri, *Separation of Transparent Layers using Focus*,
IJCV 39, 2000 (abstract): two images, one for each layer, blur assumed known, depth constant over a patch. A
patent on focus curves takes a first and a second peak a pixel (US 10880468, summary). Here the difference
is 151 placed planes, curved sheets, a blur read from the subject, and a merge. Words: "separation of
transparent layers focus", "focal stack two layers", "multiple surfaces shape from focus", "stacking
crossing bristles".

## What the design needs

One argument and one mark; no new call.

- **Section 7,** after `fold(S, planes=...)`: `fold(w, surfaces=2)  # two wings that cross: .upper, .lower,
  .rest`. And: "**Two surfaces at one place** are merged apart with `surfaces=2`. `.rest` is smooth light
  that no plane can tell apart; it belongs to neither. `trust` says, at each size of detail, how much the
  planes decide."
- **Section 4, "Which of two surfaces?",** add: "`inside=` may say `'upper'` or `'lower'` once they are
  parted."
- **Section 11, marks on light:** "*parted*, captured light divided between two surfaces by a calculation".
- **Section 14:** "A place shows one surface unless a plane is named, *or two are asked for*." And the line
  "what lies under a fibre is invented" is too strong: a fibre narrower than the blur was seen round (Joshi
  2009).
- **Before the solver, the cheap half:** one plane for each surface parts detail under 4 px. `S.plane` gives
  it.

## Doubts

- One crossing, one stack, no second reader. The outlines and the test's depths were given, not found.
- The picture takes a smooth floor off both wings after the solving. Panes look blacker than they are.
- Judge no species by a peeled picture: check each vein in a single plane first.
- No timing; some minutes on four threads for 2.6 million px. Not a thing for whole stacks yet.
- To run it again: `code/`, in the order fill, prep, focus, measure_blur, second, depths2, real, final. The
  ground's field is trial T1's, and the camera's colours were fitted to that trial's master by hand.
