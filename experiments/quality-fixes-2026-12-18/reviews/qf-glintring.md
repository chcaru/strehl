# Review of qf-glintring: the glint layer drawn to its mask's end, and the measured rim

> **Verdict, 2026-12-24.** `STREHL_GLINT_LAYER_RING=layer`: **fit to become the default once the owed
> runs pass.** `STREHL_GLINT_LAYER_RIM=measured` alone: **not fit.** Both together: **a switch only.**

Row `quality-fixes-qf-review-glintring-2026-12-23`. Reviewed: `impl/qf-glintring` at `3380b5057`, base
`935b93629`. The review used its own reference, its own places and its own breaks. No timing was taken.
Scripts, raw results and crops are in [`qf-glintring/`](qf-glintring/); `crops/captions.txt` names every
place. All figures are MEASURED unless marked.

## The reference

The lane compares with one shot of a plane, demosaiced. A demosaic spreads a point of light by itself.
The review uses all four shots of each pixel-shift group: red, green and blue are then measured at every
pixel and nothing is interpolated between colours (`truth.py`; the shots' offsets were measured by
`shift.py`). Every plane of the stack is read and each glint keeps its sharpest one. The null is the
plane two further on. Sites include crowded glints, which the lane left out: 2000 to 2951 a stack drawn
at random, plus those where the arms differ most.

For the finished picture the planes are laid into a copy of the default's master and developed with the
same recipe, so the reference goes through the same finish (`paste.py`, `seen.py`, `nearer.py`).

## 1. The missed limit: F3 measured the wrong thing

**What it measures.** F3 averages the light all the way round each ring before it takes the distance,
and first takes away each picture's own surround. So light that is missing on one side cancels light
that is added on the other. That is what a square is. A control shows it: 2 % of the core's light moved
from two sides to the other two reads 0.21 to 0.35 by F3 on the Sternocera and Cyphogastra, while a
round glow of 4 % reads 1.7 to 1.9 (`f3why.py`, same planes, over the default's distance).

**Which choice makes the ring miss.** On the lane's own planes the review gets the lane's figures to the
third digit. Measured px by px instead, on the same planes, the ring is nearer on every stack.

| Subject | F3 as written | Px by px | Eight sectors, three distances | Ring nearer, share of glints | The same with 4 % glow planted on the ring |
| --- | --- | --- | --- | --- | --- |
| Sternocera A | 0.935 | 0.842 | 0.709 | 88 % | 1.251 |
| Sternocera B | **1.025** | 0.852 | 0.728 | 87 % | 1.404 |
| Cyphogastra 1 | **1.192** | 0.947 | 0.891 | 72 % | 1.353 |
| Dragonfly | 0.938 | 0.795 | 0.683 | 89 % | 0.902 |
| Green-gold scarab | 0.907 | 0.830 | 0.788 | 81 % | 1.257 |
| Green scarab | **1.026** | 0.828 | 0.836 | 70 % | 1.693 |
| Weevil | 0.885 | 0.822 | 0.726 | 89 % | 0.899 |
| Night 11 | **1.038** | 0.740 | 0.686 | 89 % | 0.927 |

Px by px has a bias: the ring draws the plane's own noise. The sector form averages that noise down
(`f3sector.py`). It holds with the review's own planes too: Sternocera B 0.831, Cyphogastra 0.921, green
scarab 0.866, dragonfly 0.712, night 11 0.719, butterfly 0.710. By quarter of brightness the ring is
nearer or equal in every quarter, dimmest included (0.92, 0.95, 1.00, 0.77, 0.94, 0.92). The author's
reading that the dim glints lose does not hold.

**The right limit** (ARGUED): light averaged in sectors round the glint, no surround taken away,
distance from the plane at most the default's; and beside it the finished picture. The ring meets the
first on all eight. A 4 % glow fails it on five of eight; on the dragonfly, the weevil and night 11 the
default's own fault is larger than that glow.

**The finished picture.** Lightness round each glint against its own plane, developed the same way. A
place counts when the mean of a zone (1 to 3, 4 to 6 or 7 to 12 px outside the core) is more than 3 L*
off.

| Subject | Glints | Too bright: default, ring | Too dark: default, ring | A planted 4 % glow, too bright | Px where the arms differ by 6 to 12 L*: ring nearer |
| --- | --- | --- | --- | --- | --- |
| Sternocera B | 1977 | 0.0 %, 0.0 % | 5.0 %, 3.1 % | 1.4 % | 95 % |
| Cyphogastra 1 | 1869 | 0.3 %, 0.3 % | 7.1 %, 4.0 % | 0.4 % | 77 % |
| Dragonfly | 1779 | 0.7 %, 1.8 % | 9.1 %, 3.8 % | 1.3 % | 85 % |
| Green scarab | 1604 | 9.6 %, **18.0 %** | 14.1 %, 6.0 % | 17.3 % | 75 % |
| Night 11 | 445 | 2.5 %, 4.9 % | 30.8 %, 10.6 % | 13.9 % | 86 % |
| Butterfly | 1805 | 3.7 %, 4.7 % | 12.7 %, 2.7 % | 11.8 % | 82 % |

- **The glow is real on the green scarab**, and only there of note. The first 3 px stand 1.0 L* over the
  plane in the mean, against 0.6 under it by default. At the worst places a group of glints has an edge
  softer by one or two px; at native size it is not seen
  ([`crops/green-scarab-worst.png`](qf-glintring/crops/green-scarab-worst.png)).
- Everywhere the default's fault is larger: bites and steps in the light, up to whole facets
  ([`crops/dragonfly-gain.png`](qf-glintring/crops/dragonfly-gain.png)).
- At the owner's web size (2546 px) 2 to 65 thousand of 4.3 million px still differ by more than 2 L*,
  97 to 100 % of them brighter with the ring (`small.py`). The change can be seen there, as fuller
  glints.

**The ring's own worst places**, found by the review, summed over every px that differs by over 3 L*.
Glints clearly further from the plane with the ring, and clearly nearer: Sternocera B 1 and 98,
Cyphogastra 4 and 30, dragonfly 16 and 198, night 11 15 and 225, green scarab 64 and 581, butterfly 22
and 559. The true faults among them:

- Cyphogastra (7985, 2550): a faint soft rectangle of light over a streak. No plane has it.
- Cyphogastra (8550, 3067): a violet facet beside the glint, at another depth, goes soft and ends in a
  straight line.
- Sternocera B (3187, 1816): a faint smudge left of a hair joint.

All three need four times size to be seen
([`cyphogastra-worst.png`](qf-glintring/crops/cyphogastra-worst.png),
[`sternocera-b-worst.png`](qf-glintring/crops/sternocera-b-worst.png)). They are the price of drawing
one plane to the end of a square mask. They do not argue for the default, which has the same mask and a
harder edge.

## 2. The counters

They may be trusted for the direction between arms. They are not totals.

- **Squares** (`filled.py`): its own seven controls pass. Squares of 14 px planted under 300 real glints
  (`plants.py`): found at 97 % when five times the light beside them, 29 % at once that light, 2 % at
  0.6 of it. A square whose edge is 2 px soft is found at 0 % up to twice the light, 55 % at five times.
  So the count is blind to dim squares and to soft ones. **It can flatter the ring**, whose own fault is
  a soft square. Discs: never found.
- **Outlines** (`detect.py`): a closed 9 px outline is found at 59 % at three times the light under it
  and at 3 % at once that light; a 17 px one, a round one or one turned by 45 degrees at 1 % or less
  (`plants2.py`).
- **By eye, blind.** Finished pictures at four times size, arms shuffled, scored before the key was
  opened, 120 cells a stack.

| Subject | The counter's squares, 20: default clear, soft | The same 20 with the ring | 40 others, default | 40 others, ring |
| --- | --- | --- | --- | --- |
| Sternocera A | 12, 2 | 0, 1 | 1, 0 | 0, 0 |
| Green scarab | 5, 0 | 0, 2 | 0, 3 | 0, 1 |
| Dragonfly | 5, 4 | 0, 2 | 0, 0 | 0, 0 |
| Butterfly | 1, 1 | 0, 2 | 0, 0 | 0, 1 |

  The eye finds no clear square with the ring in 240 cells, and 24 by default. Of the counter's 80
  squares 23 look clearly square and 7 softly so; on the butterfly most hits are real block-shaped
  scales. The eye finds soft squares with the ring that the counter does not: 7 of 80, and 2 of 160. So
  "375 to 16" is right in sign and size of effect; "16" is too low for soft ones.

## 3. The glints themselves

Each colour's light in 3 and 5 px, the peak, the size over half the peak and the shift, against the
glint's own plane (`glints.py`). No glint is lost, moved or falsified by the ring that the default
holds, on any of the stacks measured.

| Subject | Glints | Light in 3 px, ring over default: 1 %, median, 99 % | Places over 10 % apart, and nearer the plane with the ring | Under half of the plane's light: default, ring |
| --- | --- | --- | --- | --- |
| Sternocera B | 2923 | 0.999, 1.002, 1.257 | 52, 98 % | 53, 49 |
| Cyphogastra 1 | 2551 | 0.997, 1.000, 1.019 | 7, 43 % | 5, 4 |
| Green scarab | 3298 | 0.999, 1.003, 2.636 | 838, 99 % | **350, 133** |
| Dragonfly | 2692 | 0.995, 1.001, 1.131 | 40, 100 % | 24, 16 |
| Night 11 | 712 | 0.941, 1.000, 1.103 | 16, 62 % | 3, 3 |
| Butterfly | 2897 | 0.966, 1.003, 1.409 | 358, 88 % | 24, 14 |

- **The default loses glints and the ring gives them back.** The core's neighbour glints are darkened by
  the default. On the green scarab, where 400 of the places were chosen for their difference, four are
  lost by the default and none by the ring.
- Size, shift and the red and blue shares move by under 2 % at the median and hardly in the
  tails.
- Points over twice as bright as any plane, with the ring and not by default: one on the butterfly,
  where the default has two of its own, and two on the green scarab, (5644, 1969) and (4536, 3832): both
  are in the default too, dimmer. Their planes hold a defocused disc there, so the planes cannot settle
  them.
- Light that looked like a spill, dragonfly (8847, 1757), is in the plane
  ([`crops/dragonfly-real-light-master.png`](qf-glintring/crops/dragonfly-real-light-master.png)); the
  default had dropped it.
- The old note against this ring ("lifts a veil, body level x1.4 to 1.7", `scripts/check-defaults.py`)
  was for an earlier layer. Now the level of the ring's zone rises by 1 to 7 % at the median. Against
  the planes it goes from 0.92 to 0.95, 0.93 to 0.95, 0.91 to 0.97, 0.93 to 0.98 and 0.97 to 0.99 on
  five stacks, and from 1.02 to 1.11 on the green scarab, where it is a small veil (`veil.py`).
- No sample of a master differs outside the mask on nine stacks. In the finished picture up to 16 % of
  all px differ outside it, by at most 7 of 255: the finish spreads the change (`outside.py`).

## 4. A stack the lane did not use

The butterfly `stack-1796648455445-2293`: 99 planes, 22,615 glints by the default, the layer on 26 % of
the picture. Squares 127 to 14, outlined glints 309 to 253. In the finished picture 1.03 million px
differ by over 8 of 255, more than on any stack of the lane; the ring brings back streaks on the scales
that the default dims ([`crops/butterfly-returned.png`](qf-glintring/crops/butterfly-returned.png)).
Against its planes the ring meets every form of the limit: 0.754 as F3 is written, 0.786 px by px, 0.710
in sectors (1.114 with a 4 % glow planted), nearer at 89 % of 2795 glints. The four worst places show no
fault to the eye ([`crops/butterfly-worst.png`](qf-glintring/crops/butterfly-worst.png),
[`crops/butterfly-gain.png`](qf-glintring/crops/butterfly-gain.png)).

## 5. Unset is today

The branch's program (`3dc87a70ffd7`), nothing set, against candidate 26's (`fc01530b56dd`) on the
butterfly: the masters are equal, `542524b15043f69c`. Each solved its own map and the maps are equal.
With the ring `5d063844ef63498b`. No capture folder changed.

## 6. Breaks and device tests

Eight breaks, one at a time, 17 `glint_layer` tests each, the device test included.

| Break | Tests that fail |
| --- | --- |
| none | 0 |
| the mask grown 2 px too far | **0** |
| the mask grown 2 px too little | 3, none of them about the ring |
| the ring's light 10 % too strong | **0** |
| the mask moved 2 px to the right | **0** |
| the host's sum fused | 2, `the_measured_rim_is_the_same_on_either_fold` among them |
| the device's weight in another form | 1, the same test |
| `layer` read as `lowpass` | **0** |
| unset read as `layer` | **0** |

- The author's claim holds: the two-fold test passes on the device and fails when either fold is broken.
- **No test knows what the ring draws, how far, or what unset means.** A default must not rest on that.
- `strehl-gpu`: 27 of its 32 ignored tests run on the device, 27 pass. Not run: four timings and the
  tool that fills the card.

## 7. The rim, and both

Against the review's planes the rim alone is no nearer in green: 1.017, 1.026, 1.002, 1.000 and 1.011 of
the default's distance on Sternocera B, Cyphogastra, green scarab, dragonfly and night 11. Its peaks
fall by up to 14 % (first percentile, Sternocera B). It leaves the squares. **Not fit.**

Both equals the ring in green (0.925 against 0.922 on Sternocera B). In colour, where the two differ by
8 to 20 in a and b, both is nearer to the plane at 59 % of the px on Sternocera B and 58 % on the green
scarab, and at 40 % on the Cyphogastra (`rimcolour.py`). There the planes carry a colour shift that the
render takes out, so they judge badly. **Keep it as a switch, off, for one more round.** Settle it by
moving the planes' red and blue onto green first; if the Cyphogastra still loses, remove the switch.

## 8. What is owed before the default changes

1. Two tests that fail on the five breaks above: the drawn ring equals the layer at every masked sample
   and nothing beyond the mask; `settings()` for unset, `lowpass` and `layer`.
2. Rule 51 timings, first and later render, on the device fold and on the CPU fold, the same build with
   the ring unset and on: a usual stack and one with the layer nearly everywhere (Sternocera A 30 %, or
   the butterfly 26 %), with `STREHL_FOLD_TRACE=1`, host load and peak memory (rule 53). DERIVED: the
   ring skips the low-pass excess, so it should cost no more than today.
3. One whole stack on the CPU fold with the ring, its master equal to the device's.
4. The flip itself: unset equals explicit `layer`, and explicit `lowpass` equals today's master, by hash
   on two stacks. `lowpass` stays as the way back.
5. The registry entry in `scripts/check-defaults.py`: the new default, and the veil note corrected as in
   section 3.
6. The byte freeze. VERIFIED by reading: its five rows are single-shot renders and never reach the glint
   layer, so "5 of 5" says nothing about this flip. A row or a stored hash that does reach it is needed.
7. F3 replaced in the lane's `expected.md` by an added note, not by editing the limit that was written.

## Not shown

- The review's own planes cover six stacks. For Sternocera A, the green-gold scarab and the weevil the
  lane's planes were used, with the review's measure.
- Three to eight worst places of a stack were looked at, not every place. One camera, one lens, dead
  insects.
- UNVERIFIED: the whole suites of `strehl-cli` and `strehl-core`; the lane's counts of coloured edges
  and of weave.
