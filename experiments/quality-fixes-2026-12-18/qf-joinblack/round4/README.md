# The merge rule, round 4: the veils

Status: step 1 done, step 2 (the engine change) under way. Brief: round 4 of lane `qf-joinblack`. Places are upright
master px. All three subjects are tuned on by now; a default needs one that nothing was tuned on.

## Dead before any build

- **A floor of the noise at the injected model.** The most frequent noise over the model is 1.00 in every one of the
  464 kept planes (182, 151 and 131), and under 0.98 in none (MEASURED, `qf-glintrule/gaps.py`): a floor changes nothing.
- **"A filled plane may win a middle size only if it shows detail over its true noise at the finest ones."** That
  evidence is 217 to 24,700 in the filled winners at the scarab's 311 glints and 148 to 41,000 at the dragonfly's nine
  veils (MEASURED on the copy, `apart.py`): they overlap wholly.
- **A share of the extra noise left in** (3, 10, 30 %): the scarab without the layer has 43, 99 and 179 glints under 0.7
  against 8 (copy, `first.sh`).

## The copy

`sim.py` is the fold's choice of planes in Python, on the kept planes: pooled evidence, floor, weight, weighted base, the
pull to the mean, the hull; without the lift of the site planes. Against the engine's own merge of today, green: off by
1.5 to 2.2 DN in the middle (median light 34 to 108), 14 to 24 at 90 %. Its scarab tops are the engine's (0.92 and 8 of
311 under 0.7 with the rule and no layer). `trace.py` and `told.py` say what every plane shows at a place.

## Cause 1: the weights' ceiling (all nine veils of the dragonfly)

A weight is `(evidence / 256)` to the power 8 at the four finest sizes, and its logarithm is cut off at 80
(`WEIGHT_LN_MAX`): from an evidence of 5.6e6 on, planes tie and are averaged. Under the rule filled planes get there. At
2720,3514 the planes at the ceiling go from 27 to 74 of 151 at size 3 and from 21 to 112 at size 4: the average of 112
planes, blurred ones among them, is the veil. Today's merge ties planes there too, but fewer.

**Mend:** from size 2 on the weights are measured from a reference 24 times higher (`ROOM`). The ratios between planes stay;
the tie moves to 1.3e8 (the most at sizes 2 to 4 of the traced places of the three stacks: 2.7e7). At the other end planes tie
under 5.4 times their noise, before under 2.1.

## Cause 2: a plane about ten off wins a middle size (purple patch, the beetle's haze)

A filled plane shows much at one size, with the long exposure's small noise, and less than the sharp plane at the
finer ones. **Mend, the bound:** in filled light a size adds to a plane's evidence at most as much as its finer sizes
already give (twice their pooled evidence, the fold's own ratio), and never less than with its true noise.

**The bound was chosen at 2 before line G was looked at in the engine**, on two grounds: it is the number the fold already
pools with, so no new one; and in the copy it brings the purple patch (2392,4741) to 1,410 DN of green against the
sharp plane's 1,462, and 5062,3605 to 3,696 against 3,781. In the copy a bound of 1 loses a gold glint (3960,4561),
a bound of 4 leaves the patch 19 % too green.

## Places that chose a number (spent)

Dragonfly 2720,3514; 1670,1956; 2826,3564; 2824,3484; 2726,3584; 2722,2874; 1706,2590; 2690,2874; 2814,3428; 2392,4741;
2398,4743; 1844,5569; 2727,2656; 2745,2831; 1820,5552; 3155,4707; 3274,3108. Beetle 5062,3605; 4042,3826; 5294,3247
(4345,4118 was looked at, before it was taken off the list, and chose nothing). Scarab 4137,4517; 3960,4561; 4316,5044;
4869,4976, and all 311 glints. The dragonfly's 1,087 and the beetle's 497 glints.

## Measures, fixed before the engine's pictures

- **H2:** the distance of the smoothed colour (2 px, the largest channel, of 255) from the single sharp shot, middle over a
  disc of 12 px at 5062,3605; and the same at 4345,4118 against round 3.
- **L:** the hair-and-ridge measure of `qf-glintrule/table.py` (green less its 1.5 px mean, 13 x 13 px, projected), over
  today's picture with the same layer setting; 0.9 or more.
