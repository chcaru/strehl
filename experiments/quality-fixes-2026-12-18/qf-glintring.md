# Square glints: the layer drawn to its mask's end, and the measured rim

> **Status, 2026-12-23: the ring is measured on eight stacks, the ring with the rim on four.** The ring alone
> removes the filled squares (375 to 16 over the eight). With the rim the thin outlines go as well (275 to 58
> over four). Both switches are off by default; unset, this branch gives today's bytes on three stacks.
> The lane was stopped before the rim was measured on the other four stacks. Four limits written beforehand
> are not met to the letter; they are listed below. Author-run, not reviewed, nothing timed.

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
The raw outputs of every measure are in `qf-glintring/results/`; `measure4`, `frame4`, `grid4` and `count4` have all arms.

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

| Subject | Squares: default, ring, rim, both, layer off | Outlines: the same order |
| --- | --- | --- |
| Sternocera A | 114, 5, 101, **4**, 46 | 92, 91, 40, **35**, 12 |
| Dragonfly | 43, 0, 50, **0**, 1 | 5, 1, 2, **1**, 1 |
| Green scarab | 92, 3, 98, **3**, 52 | 135, 134, 16, **19**, 9 |
| Night 11 | 6, 0, 4, **0**, 0 | 43, 30, 5, **3**, 1 |
| Sternocera B | 68, 3, not measured, not measured, 35 | 91, 76, -, -, 3 |
| Cyphogastra | 16, 4, -, -, 9 | 24, 22, -, -, 0 |
| Green-gold scarab | 31, 0, -, -, 11 | 2, 1, -, -, 1 |
| Weevil | 5, 1, -, -, 2 | 15, 11, -, -, 1 |

The ring does the squares and the rim does the outlines; neither does the other's work. Seven square hits exist
in the ring arm only. All seven were looked at; the default shows the same shapes there.

## Light and glow

Each glint is compared with its own sharpest single plane from the RAW files, one plane, never restored.
"Light" is green within 8 px over the plane's. "Ring" is the light 1 to 6 px outside the glint: its mean distance
from the plane's own ring, over the default's distance. Under 1 is nearer to the plane.

| Subject | Glints | Light: default, ring, rim, both | Ring's distance: ring, rim, both |
| --- | --- | --- | --- |
| Sternocera A | 2542 | 1.028, 1.033, 1.028, 1.033 | 0.935, 1.007, 0.950 |
| Dragonfly | 664 | 1.025, 1.052, 1.022, 1.049 | 0.938, 1.011, 0.950 |
| Green scarab | 1090 | 1.015, 1.026, 1.017, 1.028 | **1.026**, 1.005, **1.016** |
| Night 11 | 200 | 1.029, 1.049, 1.031, 1.052 | **1.038**, 1.034, 0.999 |
| Sternocera B | 2453 | 1.022, 1.027, -, - | **1.025**, -, - |
| Cyphogastra | 1012 | 1.014, 1.019, -, - | **1.192**, -, - |
| Green-gold scarab | 258 | 1.012, 1.033, -, - | 0.907, -, - |
| Weevil | 274 | 1.002, 1.022, -, - | 0.885, -, - |

- For glints that clip in the base frame the ring stands about twice as near to the plane: 0.473 and 0.435 on
  the two Sternocera passes.
- The area round the glints is 3 to 10 % brighter with the ring. No pixel differs outside the layer's mask.
- The measure fails where it should: with the layer off, clipped glints on pass A fall to 0.711; light planted
  round the default's glints raises the distance on every subject.

## Limits written beforehand that are not met

1. **F3, the glow as a figure.** The ring alone stands further from the plane than the default on the
   Cyphogastra, night 11, the green scarab and Sternocera B (bold above). With the rim, night 11 comes level and
   the green scarab stays 1.6 % over; the other two are not measured with both. By eye, at the most lightened
   places of seven stacks, no glow was found that the planes lack; the default's stepped edges and dark slits
   are the false ones ([`crops/closeup-planes.png`](qf-glintring/crops/closeup-planes.png)).
2. **Outlines, both against rim alone.** On the green scarab 19 against 16. The limit was "not more".
3. **The rim's weak channel.** Over the default's outlined glints, blue in a 15 px box falls to 0.900 on the green
   scarab with the rim alone, which is the limit itself, and to 0.949 with both. On the other three the weakest
   is 0.954 with the rim and 0.966 with both.
4. **Squares with the rim alone** rise on the dragonfly (43 to 50) and the green scarab (92 to 98). The rim should
   not be made a default without the ring.

## Coloured edges

The rim leaves red and blue as measured, so the planes' own coloured fringes come back at some glints, one pixel
wide. `fringe.py` counts coloured clusters on the display scale; it finds 195 to 199 of 200 planted ones.

| Subject | Clusters: default, ring, rim, both | New with both, gone with both |
| --- | --- | --- |
| Sternocera A | 7135, 6981, 6624, 6482 | 403, 1152 |
| Dragonfly | 2522, 2261, 2489, 2228 | 423, 798 |
| Green scarab | 13874, 14857, 14200, 15104 | 2875, 2354 |

At 30 places a set drawn by lot, the single planes have a coloured cluster at 67 to 83 % of the new places, and
at 13 to 35 % of places 12 px aside. The colour of both together is nearer to the planes than the default's at
53 % (dragonfly), 60 % (Sternocera A), 67 % (night 11) and 83 % (green scarab) of the new places. On the green
scarab the clusters rise by 9 %; that subject's arm with both was not looked at by eye. On the dragonfly and
night 11, at the owner's develop, no purple or red edge is seen that the default does not have
([`crops/developed-dragonfly.png`](qf-glintring/crops/developed-dragonfly.png),
[`crops/developed-closeup.png`](qf-glintring/crops/developed-closeup.png)).

## Costs seen

- **A faint weave of single pixels** in some rings, for example dragonfly (7600, 1612). Tiles over 1 %, default,
  ring, rim, both: Sternocera A 3544, 2201, 4675, 3070; dragonfly 1709, 1440, 1971, 1634; green scarab 9199, 6979,
  10001, 7460; night 11 55, 47, 61, 40. The ring lowers it on all eight stacks; the rim alone raises it on all
  four. The rim's worst new places on the Sternocera were looked at and show nothing.
- **A small patch of the plane's texture** round a glint where the picture beside it is smooth: green-gold scarab
  (5011, 4759). The texture is in the plane ([`crops/texture-patch.png`](qf-glintring/crops/texture-patch.png)).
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
- 17 `glint_layer` tests pass. The whole `strehl-cli` suite was not run. Clippy: 37 errors, as on the base, none
  in the changed file.

## Verdict (ARGUED from the figures above)

The ring alone is fit to be reviewed as the new default. Both together look better on the four stacks measured,
and are fit for review as a candidate, with the four points above to be judged. The rim alone is not proposed.

## Not shown, and owed before a default changes

- The rim, and both, on Sternocera B, the Cyphogastra, the green-gold scarab and the weevil. Rendered and not
  measured: both on Sternocera B (`16f5d3b664dc`), rim on the green-gold scarab (`e0291a3377ce`).
- The finished picture with both on more than the dragonfly, night 11 and Sternocera A (the last is developed,
  not looked at). The weevil's finished picture in any arm.
- Rule 51 timings of both render passes on both folds; a whole stack on the CPU fold; the full test suites; the
  change of the default itself with its byte freeze and registry entry; an independent review.
- The Cyphogastra's pass 2 is rendered with the ring and not measured.
