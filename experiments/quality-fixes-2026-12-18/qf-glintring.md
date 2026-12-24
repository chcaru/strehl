# Square glints: the layer drawn to its mask's end, and the measured rim

> **Status, 2026-12-23: every arm is measured on eight stacks.** The ring alone removes the filled squares (375 to
> 16) and is proposed for review as the default. The ring with the rim also takes most thin outlines away (407 to 96),
> but brings coloured edges to one beetle and misses more of the limits written beforehand: a switch only. The rim
> alone is not fit. The ring misses its own glow limit on four of eight stacks. Both switches are off by default;
> unset, this branch gives today's bytes on three stacks. Author-run, not reviewed, nothing timed.

Lane `impl/qf-glintring`, from main `935b93629`, row `quality-fixes-qf-glintring-2026-12-23`. Scripts, criteria
and pictures are in [`qf-glintring/`](qf-glintring/). What would count as a failure was written before any
render: [`qf-glintring/expected.md`](qf-glintring/expected.md). All figures are MEASURED on whole masters
unless marked.

## The two faults and the two switches

The glint layer draws bright glints whole from their own plane. Two faults of its edge are seen at native scale.

- **Filled squares.** Round the glint's core, which is grown with a square brush, the default draws the picture
  less what the layer's coarse light has over it. That can only take light away, so the plane's own skirt of
  light ends at the brush's edge: a square, or a dark slit beside the glint. `STREHL_GLINT_LAYER_RING=layer`,
  a switch that main has, draws the layer to the end of its mask instead.
- **Thin outlines.** The split restoration cuts green flat at 4 times the body. The smoothing of the colours
  then lends green's plateau to red and blue at its edge. `STREHL_GLINT_LAYER_RIM=measured`, new on this branch
  and off by default, keeps red and blue as measured up to 1 px from a cut sample and hands over to the
  smoothing by 3 px. It is re-applied by hand from `impl/qf-glintsquares`; nothing of that branch is merged.
  `rank` and `focus` were not built again.

## What was rendered

Whole stacks on the device fold with the desktop's settings for a four-shot capture. Default, ring and layer off
used candidate 25's packaged command line (`af3018f91427`), rim and both used this branch's program
(`a57f49a33609`). Every arm of a subject used the same map. No capture folder changed during a render.
The raw outputs of every measure are in `qf-glintring/results/`; `measure4`, `frame4`,
`grid4`, `count4`, `light`, `fringe`, `fringeplanes` and `weak` have all arms; the older files hold step 1.

| Subject | Planes | Seen before by the switches' authors? |
| --- | --- | --- |
| Sternocera, pass A | 131 | ring: yes (the review) |
| Sternocera, pass B | 169 | no |
| Cyphogastra, pass 1 | 107 | rim: yes |
| Dragonfly | 151 | rim: yes |
| Green-gold scarab | 135 | rim: yes |
| Green scarab | 182 | no |
| Weevil (no highlight groups) | 199 | no |
| Night 11, a close-up of a weevil's scales | 64 | no |

## Counts

Squares by `filled.py`, outlines by `detect.py`, both the review's own detectors; they give the review's counts
on its masters. The square detector misses one of the three squares that the review shows, so the counts compare
arms; they are not totals.

| Subject | Squares: default, ring, rim, both | Outlines: the same order |
| --- | --- | --- |
| Sternocera A | 114, 5, 101, 4 | 92, 91, 40, 35 |
| Sternocera B | 68, 3, 70, 3 | 91, 76, 34, 32 |
| Cyphogastra 1 | 16, 4, 14, 2 | 24, 22, 4, 5 |
| Dragonfly | 43, 0, 50, 0 | 5, 1, 2, 1 |
| Green-gold scarab | 31, 0, 32, 0 | 2, 1, 0, 1 |
| Green scarab | 92, 3, 98, 3 | 135, 134, 16, 19 |
| Weevil | 5, 1, 6, 1 | 15, 11, 0, 0 |
| Night 11 | 6, 0, 4, 0 | 43, 30, 5, 3 |

The layer off has 46, 35, 9, 1, 11, 52, 2 and 0 squares. The ring does the squares and the rim does the outlines;
neither does the other's work. Seven square hits exist in the ring arm only. All seven were looked at; the default
shows the same shapes there.

## Light and glow

Each glint is compared with its own sharpest single plane from the RAW files, one plane, never restored.
"Light" is green within 8 px over the plane's. "Ring" is the light 1 to 6 px outside the glint: its mean distance
from the plane's own ring, over the default's distance. Under 1 is nearer to the plane.

| Subject | Glints | Light: default, ring, rim, both | Ring's distance: ring, rim, both |
| --- | --- | --- | --- |
| Sternocera A | 2542 | 1.028, 1.033, 1.028, 1.033 | 0.935, **1.007**, 0.950 |
| Sternocera B | 2453 | 1.022, 1.027, 1.022, 1.027 | **1.025**, **1.006**, **1.035** |
| Cyphogastra 1 | 1012 | 1.014, 1.019, 1.015, 1.019 | **1.192**, 1.000, **1.202** |
| Dragonfly | 664 | 1.025, 1.052, 1.022, 1.049 | 0.938, **1.011**, 0.950 |
| Green-gold scarab | 258 | 1.012, 1.033, 1.013, 1.037 | 0.907, 1.000, 0.901 |
| Green scarab | 1090 | 1.015, 1.026, 1.017, 1.028 | **1.026**, **1.005**, **1.016** |
| Weevil | 274 | 1.002, 1.022, 1.003, 1.025 | 0.885, **1.011**, 0.874 |
| Night 11 | 200 | 1.029, 1.049, 1.031, 1.052 | **1.038**, **1.034**, 0.999 |

- For glints that clip in the base frame the ring stands about twice as near to the plane: 0.473 and 0.435 on
  the two Sternocera passes.
- The area round the glints is 3 to 10 % brighter with the ring. No pixel differs outside the layer's mask.
- The measure fails where it should: with the layer off, clipped glints on pass A fall to 0.711; light planted
  round the default's glints raises the distance on every subject.

## The limits written beforehand, arm by arm

The limits stand as they were written. F3 is written for the ring; it is applied to every arm here. F1 (squares fall
to half), F2 (light), F4 (outlines do not rise) and F5 (nothing changes outside the mask) are met by the ring and by
both on every stack. F6: no dark or blurred patch was seen beside a glint at a depth step.

| Subject | F3, glow as a figure: ring / rim / both | Weak channel in 15 px: rim / both | Rim: outlines fall | Both: squares no more than ring / outlines no more than rim |
| --- | --- | --- | --- | --- |
| Sternocera A | met / **not met** / met | met / met | met | met / met |
| Sternocera B | **not met** / **not met** / **not met** | **not met** / **not met** | met | met / met |
| Cyphogastra 1 | **not met** / met / **not met** | met / met | met | met / **not met** |
| Dragonfly | met / **not met** / met | met / met | met | met / met |
| Green-gold scarab | met / met / met | **not met** / **not met** | met | met / **not met** |
| Green scarab | **not met** / **not met** / **not met** | met / met | met | met / **not met** |
| Weevil | met / **not met** / met | met / met | met | met / met |
| Night 11 | **not met** / **not met** / met | met / met | met | met / met |

**F3.** Both together does not meet it where it was hoped: Cyphogastra 1.202 (ring 1.192), Sternocera B 1.035
(1.025). It meets it on night 11 (0.999), where the ring misses. The five worst places of each of the three stacks
where both misses were looked at beside the glint's own plane, each row lifted until the glint is white:
[Sternocera B](qf-glintring/crops/worst-glow-sternocera-b.png),
[Cyphogastra](qf-glintring/crops/worst-glow-cyphogastra.png),
[green scarab](qf-glintring/crops/worst-glow-green-scarab.png). At dim, single glints the limit finds something
real: a soft glow a few px wider than the plane's glint. The default draws a hard square block at the same places, which
the plane does not have either. On Sternocera B four of the five need a gain of 16 to 46 to be seen, where the
owner's develop has about 1.1. On the Cyphogastra the arms hardly differ by eye. Two of the green scarab's five are
noise on black ground. For the glints that clip, both on Sternocera B stands at 0.444. ARGUED: the median
is ruled by many dim glints, where the ring adds 1 % of the core's light; the bright ones, which are seen, gain.

**The weak channel**, over the default's outlined glints, lowest of red and blue (`light.py`), ring, rim, both:
Sternocera A 1.019, 0.954, 0.966; Sternocera B 1.022, **0.880**, **0.897**; Cyphogastra 1 1.010, 0.985, 0.997;
Dragonfly 1.113, 0.983, 1.114; Green-gold scarab 1.024, **0.854**, **0.839**; Green scarab 1.033, 0.900, 0.949;
Weevil 1.004, 0.930, 0.934; Night 11 1.030, 0.958, 0.990.
The green-gold scarab has two such glints. On Sternocera B the 37 of the 91 that were also measured in the planes
have red at 0.925 of the plane's by default, 0.870 with the rim, 0.888 with both (`weak.py`): the loss is real there. On
the green scarab blue goes the other way, from 0.387 of the plane's to 0.491 and 0.477.

## Coloured edges

The rim leaves red and blue as measured, so coloured fringes one pixel wide come back at some glints. `fringe.py`
counts coloured clusters on the display scale; it finds 195 to 199 of 200 planted ones on four stacks.

| Subject | Clusters: default, ring, rim, both | New and gone with both |
| --- | --- | --- |
| Sternocera A | 7135, 6981, 6624, 6482 | 403, 1152 |
| Sternocera B | 7219, 7127, 6673, 6619 | 462, 1167 |
| Cyphogastra 1 | 2768, 2714, 4509, 4306 | 1946, 590 |
| Dragonfly | 2522, 2261, 2489, 2228 | 423, 798 |
| Green-gold scarab | 1469, 1398, 1566, 1534 | 377, 356 |
| Green scarab | 13874, 14857, 14200, 15104 | 2875, 2354 |
| Weevil | 1396, 1378, 1313, 1307 | 160, 231 |
| Night 11 | 1534, 1383, 1626, 1491 | 284, 332 |

Thirty new places a stack, drawn by lot, were held against the single planes with `fringeplanes.py`. On seven stacks
the planes have a coloured cluster at 67 to 97 % of them (10 to 35 % at places 12 px aside), and the colour of both is
nearer to the planes than the default's at 53 to 90 %.

**The Cyphogastra is the exception.** Its clusters rise by 56 % with both and by 63 % with the rim (in the finished
picture 9165, 9095, 14125, 13848), and only 23 % of the new places are nearer to the planes. Its single planes carry a
colour shift of several px that the render takes out, so there the planes are a poor judge of colour (seen in
the crops, not measured). At native size none of it is seen; at 4 times size thin magenta and teal rims are seen at
bright glints that the default does not have
([`crops/cyphogastra-colour.png`](qf-glintring/crops/cyphogastra-colour.png)). The limit says "seen at native
scale". By the letter it is met; the reviewer should judge it.

**The green scarab**, 9 % more clusters with both. At native size and at 4 times no new edge is seen in the finished
picture ([`crops/green-scarab-native.png`](qf-glintring/crops/green-scarab-native.png)). At the strongest new
places the planes have the same red and yellow edges, and the default's white outlines are the false ones
([`crops/green-scarab-colour.png`](qf-glintring/crops/green-scarab-colour.png)). The four outlines that both has and the
rim has not are glints with a blue or pale crescent that the planes have too, or a glint beside a bright neighbour
([`crops/green-scarab-outlines.png`](qf-glintring/crops/green-scarab-outlines.png)).

## The finished pictures

At the owner's recipes the squares go and the glints become round, on every stack looked at:
[Sternocera A](qf-glintring/crops/developed-sternocera-a.png), [dragonfly](qf-glintring/crops/developed-dragonfly.png),
[night 11](qf-glintring/crops/developed-closeup.png), [green-gold scarab](qf-glintring/crops/developed-green-gold.png),
[Cyphogastra](qf-glintring/crops/developed-cyphogastra.png), [Sternocera
B](qf-glintring/crops/developed-sternocera-b.png). The weevil has few faults to mend: 53 thousand pixels differ
by more than 8 of 255 with the ring and 118 thousand with both, and at native size the three pictures look alike
([native](qf-glintring/crops/weevil-native.png), [4 times](qf-glintring/crops/weevil-4x.png)).

## Costs seen

- **A faint weave of single pixels** in some rings, for example dragonfly (7600, 1612) and weevil (2140, 3144). Tiles
  over 1 %, default, ring, rim, both: Sternocera A 3544, 2201, 4675, 3070; Sternocera B 5139, 3749, 7601, 5998;
  Cyphogastra 1 92, 89, 125, 105; Dragonfly 1709, 1440, 1971, 1634; Green-gold scarab 840, 644, 950, 690; Green
  scarab 9199, 6979, 10001, 7460; Weevil 149, 118, 160, 132; Night 11 55, 47, 61, 40.
  The ring lowers it on all eight stacks. The rim raises it on all eight. Both raises it on Sternocera B and the
  Cyphogastra. The worst new places on both Sternocera passes were looked at and show nothing.
- **A small patch of the plane's texture** round a glint where the picture beside it is smooth: green-gold scarab
  (5011, 4759), seen in the finished picture at 4 times as a pale smudge. The texture is in the plane
  ([`crops/texture-patch.png`](qf-glintring/crops/texture-patch.png)).
- None of the earlier harms of `rank` and `focus` at the dragonfly's places with the ring.

## A smaller ring

Replayed on Sternocera A. Squares: full ring 5, one pixel 8, soft from 1 to 4 px 7, soft from 2 to 6 px 6. The
distance from the planes' rings: full 0.935, then 1.022, 1.012 and 0.995. The full ring is the nearest and leaves
the fewest squares, so no smaller one is proposed.

## Proof of the switch

- Unset, this branch's program gives today's masters byte for byte: night 11 `cc01f466981193a7`, green scarab
  `af2f8af5f5405132`, dragonfly `754588422a1482eb`.
- `the_measured_rim_is_the_same_on_either_fold` puts the same raw frames through the device and the host fold:
  totals and picture are equal bit for bit. It fails with the host's addition fused and with the device's weight
  interpolated in another form. It is marked `#[ignore]`: it needs the device.
- 17 `glint_layer` tests pass. Whole suites, switches unset: `strehl-cli` 774 passed, 13 failed, 38 ignored, the 13
  names of `integration/c20`; `strehl-core` 1181 passed, 0 failed, 13 ignored; `strehl-gpu` 10 passed, 0 failed, 32
  ignored (they need the device and were not run). Byte freeze: 5 of 5.
- `rustfmt --check` passes on the changed file. Clippy: 37 errors, as on the base, none in the changed file.

## Verdict (ARGUED from the figures above)

- **Ring: fit for review as a default.** Its one missed limit is F3, on four of eight stacks, by a soft glow at dim
  glints that takes the place of a square block.
- **Ring and rim: fit for review as a switch only.** It gives the best picture on the Sternocera and night 11, but misses
  F3 on three stacks and the weak channel's limit on two, and brings coloured edges to the Cyphogastra.
- **Rim alone: not fit.** Squares rise on five of eight stacks and the weave on all, and it misses the weak
  channel's limit on two.

## Not shown, and owed before a default changes

- Rule 51 timings of both render passes on both folds; a whole stack on the CPU fold; the 32 device tests of
  `strehl-gpu`; the change of the default itself with its byte freeze and registry entry; an independent review.
- The Cyphogastra's pass 2 is rendered with the ring and not measured.
- Whether the Cyphogastra's coloured edges come from the colour shift in its planes.
- Every stack is one owner's beetles, a dragonfly and a weevil, from one camera and one lens.
