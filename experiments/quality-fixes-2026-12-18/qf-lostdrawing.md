# Fine drawing that the shots hold and the picture lacks

> **Status, 2026-12-26: diagnosis done and reviewed ([review](reviews/qf-lostdrawing.md)); its five
> mends are in. No engine code.** The merge loses the drawing, not the finish. Coarse sizes come from
> planes far out of focus, the sum falls below every plane, and the last clamp writes the least value of
> all planes. `STREHL_PYRAMID_PITS=two-reads` with the haze rule brings the dragonfly's wing back nearly
> whole, and 60, 89 and 35 % of the lost squares of the three subjects. Its true price is new smooth
> patches of light that no sharp shot has, on the dragonfly and the beetle; and it runs on the processor
> only. The scarab's bare ground gains 0.15 DN, over the line of 0.1, and that does not show after
> Develop. The extent, 5 to 6 % of the squares badly lost, stands for two subjects, in windows cut at a
> fault. The scarab's loss is mostly another cause.

Lane `impl/qf-lostdrawing`, from `ccbad0dfc`, row `qf-lostdrawing-2026-12-25`. No engine code was
changed. The tool is `scripts/bench` on three kept windows: the dragonfly (151 planes), the beetle
(131), the green scarab (182). Places are upright px of the full picture. Light is in sensor steps (DN)
over black. Figures are MEASURED by the script named beside them, unless marked. The windows were filled
by an older build, so every fold here is a look and no proof of that build. Figures marked *review* are
the reviewer's, by its own measures and cells.

## 1. Merge or finish

**The merge.** At dragonfly 2960,3570, green, detail of 1 to 4 px, square of 32 px (`q1.py`): plane 102
has 33.5 DN, the whole render's own merge 12.6, the finished picture 12.7, and 12.7 again without the
glint layer. *Share* is the strength against plane 102 (0.38 here), *slope* how much of its own pattern
is held (0.22), *alike* the correlation (0.64). The measure can fail: plane 102 blurred by 2 px reads
share 0.68 and slope 0.55, by 3 px 0.52 and 0.34.

**Why 34 and 13 here and 45 and 16 in the review.** The same measure, another square and another picture
(`why45.py`, `wing64.py`). A side of 64 px reads 44.3 for plane 102 and 15.6 for the finished picture; a
side of 80 reads 45.5 and 15.7. This record uses a side of 32 and the merge. The review's scripts do not
hold that command, so the side is INFERRED from the figures. The ratio is the same, 0.31 to 0.38. The
review's "noise 9" is the noise of one px at 210 DN (9.3); 2.4 of it is left in the band.

## 2. The positive control

The merge of `bench/replay.py` on a piece round the wing, with some planes only (`q2.py`). With all
planes it is the whole render's merge within 0.00 DN there.

| Planes | Share, after the clamp | Alike |
| --- | --- | --- |
| 99 to 108 | 1.02 | 0.99 |
| 90 to 115 | 0.98 | |
| 80 to 125 | 0.83 | |
| 60 to 150, 0 to 115, all | 0.38 | 0.64 |
| all, the sum **before** the clamp | 0.93 | 0.93 |

The drawing goes through the merge when the far planes stay away. With all planes the sum still holds
it. But that sum has a light of -1,679 DN.

## 3. The mechanism

**The fine sizes choose right, the coarse ones choose far planes, their sum falls below every plane, and
the last clamp writes the map of least values.**

Share of the weight within 8 planes of plane 102, by size, and the light that each size adds (`q3.py`):

| Size, px | 2 | 4 | 8 | 16 | 32 | 64 | 128 | 256 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Weight near plane 102 | 0.92 | 0.98 | 0.95 | 0.23 | 0.00 | 0.12 | 0.17 | 0.18 |
| Light added, merge | | | | -133 | -1,679 | -3,935 | | |
| Light added, plane 102 | | | | -24 | -249 | -3,316 | | |

Planes 0 to 7 take 16 and 32 px. A light of over 3,000 DN stands about 141 px away. In those planes it
is a wide disc, and its edge is strong at 16 and 32 px. The sum is -1,827 DN; plane 102 has 243.

**What the clamp does there, in the code's own terms.** `BandMerge::finish_with_report` (`strehl-core`,
`pyramid.rs`) adds the merged sizes up, undoes the site lift, and then calls `BandMerge::clamp_hull`
under `Hull::InputRange`, the default: `*p = p.clamp(lo[c], hi[c])`. `lo` and `hi` are the least and the
greatest value of all placed planes, for each px and each site plane, at the full size. Where the sum
lies below every plane, each px on its own becomes `lo[c]`. So the sum's drawing is not dimmed, it is
replaced, and what stands there is the least of 151 planes at every px: a smooth, blotchy field. On the
card it is `Kernel::ClampHull`, the last step of `finish_planes`.

In 40 x 40 px round the wing **every green px of today's merge is that least value, to the bit**
(`joincheck.py`). This is the join lane's finding, met again on a fold of my own. No single plane gives
it: plane 102 holds 8 % of the least values, 104 and 105 7 % each.

Ruled out at the wing:

- **The noise gate and the averaging.** The gate's share of chosen weight is 1.00 at every size.
- **A tie at the weights' ceiling.** No plane is at it; the greatest logarithm is 67, the ceiling is 80.
- **The finish and the glint layer** (section 1). **The one-exposure rule's cause:** with it the figures
  are the same.

**The same case as the pits, or another?** The pit lane found two causes
([qf-pitfloor.md](qf-pitfloor.md), section 2). The wing is its second one, alone: the fine sizes hold
the grain, the coarse ones give too little light, the clamp writes over it. It is not its first: at 2, 4
and 8 px the near planes have 0.92 to 0.98 here, against 0.04 to 0.72 in the named pits. The setting
differs too: no pit, no depth step at the place, only a bright thing 140 px off.

## 4. Which existing switch brings it back, and its price

BACK, fixed first: 0.8 or more of the sharp plane's fine structure and alike 0.8 or more; nothing new on
dark flats; the bare ground within 0.1 DN. Arms are the engine's own folds of the kept windows
(`folds.py`, `owed.py`), judged on the merge. *Bound* is a try in the numpy copy, not an engine result
(section 6).

| At the wing, 2960,3570 | Share, square of 32 px | Alike | Share, 64 px | Finished, 64 px | Back |
| --- | --- | --- | --- | --- | --- |
| today | 0.38 | 0.64 | 0.32 | 0.35 | |
| haze | 0.76 | 0.87 | 0.60 | 0.67 | no, the left half stays flat |
| haze from size 1 | 0.76 | 0.87 | 0.60 | 0.67 | no |
| **`two-reads` with haze** | **0.94** | **0.95** | **0.93** | 1.03 | **yes** |
| one exposure | 0.38 | 0.64 | 0.32 | 0.35 | no, as today |
| hull for each size (`per-level`) | 1.00 | 0.93 | 0.97 | 1.09 | yes, but see its price |
| `without='clamp'` | 0.93 | 0.93 | 0.91 | | no: the light is far below black |
| bound (copy) | 0.93 | 0.90 | 0.91 | | yes, but see its price |

The measure fails as it must: plane 102 blurred by 2 px reads 0.63 at 64 px, by 4 px 0.36. The finished
shares stand against an unfinished plane, so the restoration's sharpening flatters them. Crop:
[wing](qf-lostdrawing/crops/wing.png).

**Nearly whole, not whole.** The table is one square. Of 35 cells of 40 px round the wing that near
planes alone can hold, two-reads brings 29 to 0.8 or more, and 3 stay under half. Today has 6 and 26,
haze 22 and 8 (review, `wing.py`).

**Over all squares with real drawing** (section 5; dragonfly 2,698, beetle 1,852, scarab 248), in this
order. *Lost* is a slope under 0.5. *Back* is the share of today's lost squares.

| Arm | Lost, % | Back, % | Too light, % | Too dark, % |
| --- | --- | --- | --- | --- |
| today | 9.6, 14.4, 12.5 | | 2.1, 2.1, 2.4 | 8.5, 8.7, 8.5 |
| haze | 3.2, 2.4, 11.7 | 41, 53, 3 | 1.3, 1.3, 0.0 | 2.4, 2.0, 4.8 |
| haze from size 1 | 2.9, 1.1, 8.9 | 51, 70, 6 | 1.3, 0.3, 0.0 | 2.2, 1.6, 4.8 |
| **two-reads** | **1.9, 0.3, 6.0** | **60, 89, 35** | 1.3, 1.1, 0.4 | 1.1, 0.2, 0.8 |
| one exposure | 8.5, 13.2, 6.9 | 6, 3, 19 | 1.6, 2.0, 0.4 | 7.6, 6.4, 7.7 |
| per level | 2.1, 0.9, 9.3 | 52, 53, 3 | 2.3, 3.2, 2.8 | 2.8, 4.5, 5.2 |
| no clamp | 1.6, 1.0, 8.9 | 62, 74, 10 | , 2.0, | , 46.3, |
| bound (copy) | 1.6, 0.5, 6.5 | 64, 90, 23 | 2.7, 1.1, 3.6 | 1.1, 1.0, 3.2 |

*Too light* and *too dark*: squares with smooth light outside the range of the eleven planes round the
sharp one (`falselight.py`; its made fault reads 80 to 98 %). Today's too dark squares are the
least-value fill.

**These two columns are a balance: they hide that new patches come where old ones go.** Counted apart,
in cells of 40 px (review, `cost.py`; 3,075, 1,578 and 447 cells; its made fault makes 80 to 91 % of
them too light):

| New / gone, too light | Dragonfly | Beetle | Scarab |
| --- | --- | --- | --- |
| haze | 9 / 32 | 8 / 35 | 0 / 4 |
| haze from size 1 | 12 / 32 | 1 / 42 | 0 / 5 |
| **two-reads** | **18 / 33** | **8 / 35** | **0 / 5** |

**The new light is the cure's true price, and the dragonfly has the most of it.** At 2869,3489 a green
patch grows at the edge of the bright band, plain to see as developed; the haze rule alone does not make
it. At 2329,5289 the vein is back, but a dark hole and a grey haze lie round an old false patch. This
lane had named the beetle's veils only.

**Newly lost squares:** two-reads none on any subject; haze 2, 0, 2; one exposure 6, 3, 5; per level and
the bound none.

| Price | haze | from size 1 | two-reads | one exposure | per level | bound |
| --- | --- | --- | --- | --- | --- | --- |
| Bare ground, worst ring, beetle 5310,2913, DN | +0.05 | +0.04 | +0.05 | +0.01 | **+1.67** | **+0.78** |
| the same, scarab 4763,5299, DN | **+0.15** | **+0.15** | **+0.15** | **+0.19** | **+2.74** | **-1.12** |
| Dark flats, fine structure over today, middle: dragonfly | 1.00 | 1.00 | 1.00 | 1.00 | 0.49 | 1.00 |
| beetle | 1.31 | 1.36 | 1.33 | 1.00 | 1.42 | 1.21 |
| scarab | 1.00 | 1.00 | 1.00 | 1.00 | 0.27 | 1.00 |
| Bright / dark rim, %, dragonfly (today 0.5 / 0.8) | 0.5 / 0.7 | | 0.5 / 0.4 | 0.5 / 0.7 | 0.6 / 0.8 | 1.0 / 0.4 |
| beetle (today 0.0 / 2.5) | 0.0 / 0.9 | 0.0 / 0.6 | 0.0 / 0.5 | 0.0 / 0.9 | 0.0 / 2.3 | 0.0 / 0.2 |
| scarab (today 10.1 / 7.1) | 7.9 / 5.2 | 5.7 / 1.6 | 3.9 / 1.4 | 0.2 / 1.6 | 10.2 / 6.9 | 4.7 / 1.6 |

- **The ground line (0.1 DN) holds on the beetle and fails by the letter on the scarab, for every arm.**
  With haze, two-reads and one exposure the scarab's bare ground gains 0.15 to 0.19 DN, nearly all of it
  blue (`ground2.py`: with haze red 0.01, green 0.00, blue 0.24, on a ground of 1.7, 10.3 and 5.7).
  Two-reads adds nothing to what the haze rule does there. **It does not show after Develop:** at
  4763,5299 no px changes at all as developed, and none by more than 1 of 255 at 2 stops brighter
  (review, `ground8.py`). The dragonfly's window has no ground.
- **How the ground was found.** The rule of `arms.py` found none, for the windows are cut close.
  `ground.py` takes dark flat light nearer to the cut; both pieces were looked at and are bare ground.
  Small dark pieces inside the beetle gain up to 4.6 DN with haze and with two-reads (5198,3032). That
  is dark skin, not ground. As developed its mean gains up to 0.3 of 255, about 1 at 2
  stops brighter (review).
- **The dark flats line fails on the beetle by the letter**, for haze and for two-reads. What they add
  there is drawing and not grain (`flat.py`): of the 24 squares that gain over 1.2 times with two-reads,
  16 show what stands in two planes running, 8 are mixed, none is grain. A plane's own grain reads as
  grain in 35 of 40.
- **Rims** (`rims.py`): three glints by lot and the hardest edge a subject, against the eleven planes
  round the sharp one. Made fault: 14 to 20 % bright, 30 to 56 % dark. No arm makes a rim that today
  does not have, but the bound widens one on the dragonfly. Four places a subject are few.
- **Two-reads and haze leave smooth green veils on the beetle's skin**, at 4336,3152 and 4208,3504,
  where today is flat altogether. The haze rule from size 1 has none there. Crop:
  [beetle](qf-lostdrawing/crops/beetle.png).
- **Two-reads is on the processor only and nothing is timed.** It reads every plane twice.

**The hull for each size** is no way out. It lays a visible grid of px round glints and in the veils
([scarab](qf-lostdrawing/crops/scarab.png), 4400,5148; [beetle](qf-lostdrawing/crops/beetle.png),
4208,3504), lifts the bare ground by 1.7 and 2.7 DN with a visible step, and needs the site lift off.
How much of the lifted ground comes from the missing site lift alone is NOT told apart: that control was
taken out of a queue nineteen deep. Its earlier record: SYNTHESIS facts 1803 and 1878 and V-SPEED
refused it as a cure for a halo, on which it does nothing (1,263.3 against 1,260.3 DN); lane `qf-haze`
refused it for a lifted ground (green median 3.05 against 1.14 DN) and for small yellow and green
patches by the rim. Both harms are met again here.

## 5. How wide

**A square with real drawing** (32 px, 512 px or more inside) passes three tests (`places.py`, committed
before any place was seen): detail of 1 to 2 px over 4 times the noise at its best plane; under half of
that 10 planes before and 10 behind, which the edge of blurred light is not; and the next plane shows
the same. With the best plane and 12 on each side taken away 0.4, 0.4 and 3.2 % of all squares still
pass: that is the measure's error.

| | Dragonfly | Beetle | Scarab |
| --- | --- | --- | --- |
| The review's bound, under a quarter | 9 % | 13 % | 25 % |
| Squares with real drawing | 2,698 | 1,852 | 248 |
| Badly lost, under a quarter | **5.4 %** | **6.0 %** | **4.4 %** |
| Lost, under half | 9.6 % | 14.4 % | 12.5 % |
| of these flat / showing another drawing | 8.9 / 0.7 % | 14.3 / 0.1 % | 9.7 / 2.8 % |

*Another drawing* (`other.py`): as much fine structure as the plane, but not its own. Such a place is
not flat, for example 2672,2264, where today shows two surfaces and nothing is missing by eye.

**What these figures stand for.** They are shares of three windows that were cut where something was
wrong, not shares of an animal or of a picture. For the dragonfly and the beetle the review's other
cells and other rule agree: 4.3 and 5.9 % under a quarter. **For the scarab there is no one figure:**
4.4 % by this lane's squares, 28 % by the review's, which take in the glints. Its loss lies beside
glints and is mostly another cause: 5 % of its lost cells stand at the clamp, against 83 % on the
dragonfly and 87 % on the beetle (review, `extent.py`).

**Why they are lost** (`least.py`, rules fixed first). A: half or more of the px at the least of all
planes. B: a fine size won by far planes. C: an average of many planes. D: none of these.

| | A, the clamp | B | C | D |
| --- | --- | --- | --- | --- |
| Dragonfly, 260 | 214 (82 %) | 18 | 0 | 28 |
| Beetle, 267 | 248 (93 %) | 6 | 0 | 13 |
| Scarab, 31 | 9 (29 %) | 10 | 0 | 12 |

The beetle's A squares lose at 4 to 32 px (near planes win 0.62, 0.25, 0.26, 0.58), the scarab's also at
2 and 4 px (0.47 and 0.16): the pit lane's first cause. That is why haze alone does nothing for the
scarab and two-reads does. D is often a glint taken from another exposure: one exposure brings back 50,
62 and 50 % of D.

**The twelve places a subject**, six by lot from the lost squares and six from all real ones. *Least*:
share of px at the least of all planes. *Slope*: structure held against the sharp plane. H haze, 1 haze
from size 1, P two-reads, E one exposure, L per level, B bound.

| Subject, place | Drawn from | Slope | Least | Why | Back by |
| --- | --- | --- | --- | --- | --- |
| dragonfly 2704,3736 | lost | 0.30 | 0.96 | A | H 1 P B |
| dragonfly 2928,3064 | lost | 0.21 | 0.97 | A | H 1 P L B |
| dragonfly 2256,3736 | lost | 0.33 | 0.62 | D | B |
| dragonfly 2992,3512 | lost | 0.16 | 1.00 | A | H 1 P L B |
| dragonfly 2608,2776 | lost | 0.23 | 1.00 | A | none |
| dragonfly 2672,2264 | lost | 0.50 | 0.33 | D | none |
| dragonfly 2736,4184 | any | 1.02 | 0.06 | not lost | |
| dragonfly 2320,4760 | any | 0.98 | 0.00 | not lost | |
| dragonfly 3056,5080 | any | 0.76 | 0.36 | not lost | |
| dragonfly 3056,3672 | any | 0.43 | 0.90 | A | H 1 P L B |
| dragonfly 3152,4536 | any | 0.89 | 0.27 | not lost | |
| dragonfly 2320,4920 | any | 0.98 | 0.02 | not lost | |
| beetle 4112,3504 | lost | 0.46 | 0.95 | A | H 1 P L B |
| beetle 4112,3248 | lost | 0.27 | 0.98 | A | H 1 P L B |
| beetle 4272,3248 | lost | 0.26 | 0.63 | D | none |
| beetle 4080,3728 | lost | 0.20 | 1.00 | A | H 1 P L B |
| beetle 4272,3920 | lost | 0.18 | 1.00 | A | P B |
| beetle 4336,3536 | lost | 0.29 | 0.95 | A | H 1 P L B |
| beetle 4688,4464 | any | 0.99 | 0.12 | not lost | |
| beetle 3792,4464 | any | 0.99 | 0.16 | not lost | |
| beetle 4656,3152 | any | 0.94 | 0.16 | not lost | |
| beetle 4848,3248 | any | 0.91 | 0.42 | not lost | |
| beetle 3888,3824 | any | 0.98 | 0.74 | not lost | |
| beetle 4976,4592 | any | 0.95 | 0.51 | not lost | |
| scarab 4208,5340 | lost | 0.26 | 0.96 | A | P |
| scarab 4304,5116 | lost | 0.31 | 0.66 | B | none |
| scarab 4560,5244 | lost | 0.24 | 0.99 | A | P |
| scarab 4400,5148 | lost | 0.49 | 0.90 | A | P L |
| scarab 4656,4796 | lost | 0.45 | 0.25 | D | E |
| scarab 4304,4540 | lost | 0.37 | 0.49 | D | B |
| scarab 4368,4732 | any | 0.14 | 0.37 | D | none |
| scarab 4592,4508 | any | 0.89 | 0.36 | not lost | |
| scarab 4112,5084 | any | 0.13 | 0.44 | B | P |
| scarab 4528,4924 | any | 0.89 | 0.05 | not lost | |
| scarab 4432,5052 | any | 0.94 | 0.26 | not lost | |
| scarab 4688,4540 | any | 0.88 | 0.43 | not lost | |

By eye 2672,2264 and 2256,3736 are false alarms of the lost kind: the first shows a second surface, at
the second the sharp plane holds a harder glint.

**"At the least of all planes" as a map.** 39.8, 51.0 and 53.9 % of the inner greens are at the least,
0.03 to 0.06 % at the greatest. The join lane has 37, 52 and 53 % by its own script. At its wing place
my fold gives 100 %, as it found.

| | Dragonfly | Beetle | Scarab |
| --- | --- | --- | --- |
| Of the px at the least: drawing | 44.5 % | 72.2 % | 19.1 % |
| plain dark | 11.8 % | 22.1 % | 25.5 % |
| plain and lit | 9.4 % | 0.1 % | 0.3 % |
| not clear | 34.2 % | 5.6 % | 55.1 % |
| Of the drawing's px at the least, in lost squares | 28 % | 28 % | 24 % |
| Lost squares found by a share of 0.9 and over | 79 % | 90 % | 23 % |
| and how many so named are lost | 81 % | 71 % | 78 % |
| found by a share of 0.5 and over | 90 % | 97 % | 58 % |
| and how many so named are lost | 37 % | 30 % | 32 % |
| Rank correlation with the slope | -0.61 | -0.75 | -0.64 |

So a map of "0.9 or more at the least" is a good alarm on the first two and misses most on the scarab.
It needs no sharp plane, only the least and the merge. It must be read inside drawing: plain dark places
are at the least by nature. Three in four px of drawing at the least are not lost.

## 6. What none of them brings back

After two-reads or haze from size 1, 3.6, 1.4 and 8.1 % of the real squares are still not back
(`either.py`); any switch at all, 63, 21 and 14 squares. Haze from size 1 adds only 9, 4 and 0 squares
to two-reads. On the dragonfly they lie by very bright things: the brightest square within 100 px has 50
times their light (middle), 7 times at the squares that come back. Examples: 2864,3640; 2608,2776;
2928,3224 ([dragonfly](qf-lostdrawing/crops/dragonfly.png)).

There the planes must be very near (`restonly.py`, share and alike):

| | 9 planes | 25 planes | all |
| --- | --- | --- | --- |
| 2864,3640 | 0.80 / 0.98 | 0.44 / 0.81 | 0.12 / 0.23 |
| 2928,3224 | 0.98 / 0.99 | 0.87 / 0.98 | 0.35 / 0.75 |
| 2608,2776 | 0.95 / 1.00 | 0.69 / 0.97 | 0.33 / 0.73 |
| 2704,3608 | 0.72 / 0.98 | 0.38 / 0.85 | 0.23 / 0.28 |

**Tried on the kept planes and dead** ([crop](qf-lostdrawing/crops/tried-and-dead.png)):

- **A smooth lift** of the sum into the planes' range, in place of the clamp (`tries.py lift`): false
  green and cream bands.
- **One weight a plane for all sizes** where the merge stands at the least (`patch.py`): 69 % of the
  dragonfly's lost squares back, even from today's merge, but white and blue lobes at 2608,2776 and
  2320,5272. The strongest detail there is the edge of a blurred disc.
- **The join lane's bound in its general form**, "a size may add at most as much as the finer sizes
  there already give, never less than today" (`tries.py bound`). A TRY IN THE COPY, not an engine
  result. Without the haze rule it does about what two-reads does: 64, 90 and 23 %. At the wing alike
  0.90. Dark flats: 1.00, 1.21, 1.00 in the middle, single squares to 5.4. Glints: a brighter rim on the
  dragonfly (1.0 against 0.5 %), smaller ones on the scarab. **Its price rules it out as it stands:**
  the bare ground moves by 0.78 DN on the beetle and by 1.12 on the scarab, and it paints smooth red,
  green and grey patches that no sharp plane has (2928,3224; 2928,3064; beetle 4848,4208; scarab
  4400,5148).

**One proposal for an engine round (ARGUED, not built).** The form that the depth-window review left
standing, two folds joined in the picture, with two things this lane adds. First fold: two-reads. Second
fold: the planes within 4 of the place's own depth. The second is taken only where the first still
stands at the least of all planes in half or more of the px within 6 px. The depth is the peak through
focus that passes the three tests of section 5, not the strongest detail; where no peak passes, the
first fold stays.

*What kills it, on kept planes and before any Rust:* the numpy merge of near planes with this mask must
(1) bring 2864,3640, 2928,3224 and 2608,2776 to 0.8 and alike 0.8; (2) lay no lobe at 2608,2776,
2320,5272 and 2864,3640, by eye and by `falselight.py` no more than two-reads' 1.3 % too light; (3)
leave the bare ground within 0.1 DN of two-reads'; (4) beat a placebo, the same mask with planes 24 off.
One miss ends it. `patch.py` misses (2) today with the simpler depth.

**Is it worth it? Not first.** Two-reads gives most of the gain and exists; the remainder is 2 to 8 % of
the squares. The better next step is two-reads on the card, with the haze rule from size 1 under it.

**Why two-reads refuses the haze rule from size 1** (review, READ in the code). The refusal is right as
the code stands. The second read works out the haze share at sizes 2 to 4 only. With the rule from size
1, its size 1 would lack the share that the first read gave it, and the chain that carries the evidence
down would start a size too early and never be stepped. Taking the refusal out alone would be wrong;
lifting it needs about twenty lines. The reviewer ran the arm in a COPY, not in the engine, on the
beetle: the green clouds go (4208,3504 from 54.1 to 38.5 DN, where the near planes have 39 to 45), new
patches fall from 8 cells to 1, and as much drawing comes back. The dragonfly was not run. There the
haze rule from size 1 makes slightly more new light than from size 2, so it may do nothing for the green
patch at 2869,3489.

## 7. The toolbox, as met at this work

**Where a page misled**

- `fold` does not say that `STREHL_HULL=per-level` runs on the processor only and needs
  `STREHL_SITE_LIFT=off`. One learns it from the program's refusal, after the wait for the card.
- `lost` at the wing says "the merge or a later step lost it: `w.why`, then `fold`". Right, but 200 px
  gives a share of 0.38 and 40 px gives 0.16. The page does not say that the answer hangs on the size
  asked for.
- `window()` opens a stack only by its capture folder and its note. A kept folder of another store or
  build needs `Window(folder, program, store, turn)`, which no page has.
- The pages do not say that two-reads refuses the haze rule from size 1.

**Where a tool was missing**

- `fold(planes=...)`: a fold with some planes only. It is the positive control of every "the merge lost
  it".
- A map of "at the least of all planes", and the least and greatest of all planes over a window. Now
  `least.py` and `tries.py range`.
- `by_size` and `why` tell one place. There is no map over squares of what is lost and by which
  mechanism. Now `places.py`, `least.py`.
- No check of the bare ground, of dark flats, of rims, or of smooth light that no sharp plane shows. Now
  `ground.py`, `flat.py`, `rims.py`, `falselight.py`.
- `finish` needs its measured numbers, the camera and an inset place put together by hand. `replay`
  refuses the dragonfly's window (over 8 GB) where fewer threads would fit, and it can change weights
  but not evidence.
- No row of crops with one framing and one display for several arms, with the sharp plane first. Now
  `crops.py`.

**What the bench should do itself**

- Set `OPENBLAS_NUM_THREADS` and `OMP_NUM_THREADS` before numpy is loaded. A program of mine that only
  waited for the card held 1.49 GB of the PC's commit room; with 4 threads it held 0.24 GB.
- Know the further slots, `gpu2.lock` and `gpu3.lock`. `render.held` knows only the first, so an old
  ticket in second or third place keeps a slot empty for everybody. `common.py` has a `held` that takes
  any of the three.
- Let its helper that gives the lock back be told apart from other children. My memory guard ended it by
  mistake once.

`tools.py` asks `lost`, `by_size` and `why` at the wing as a stranger would. Only `lost` was run; the
other two waited for the card and were taken out of the queue.

## 8. What was not done, and limits

- The site-lift control of the per-size hull (`owed.py control`), and `by_size` and `why` as a stranger.
- No whole render, no engine change, no timing. Nothing was judged in a finished picture but the wing.
- The windows come from an older build. Every fold says so itself.
- The bound, the lift and `patch.py` are numpy tries. The copy agrees with the engine's haze fold within
  0.0006 DN at 99 % of px, 0.19 at most.
- `places.py` cannot see drawing that no plane shows for 10 planes' width, or two surfaces at one place.
- Limits not kept: the guard ended two of my programs at 6.5 GB (`q2.py`, `joincheck.py`), both were
  mended. A few times two small Python jobs ran at once. For about an hour two tickets of mine stood in
  the queue, which was then allowed; the second was taken out when the rule changed.
- Kept for the review: `G:\strehl-work\qf-lostdrawing\out` (the folds as arrays, the logs).
