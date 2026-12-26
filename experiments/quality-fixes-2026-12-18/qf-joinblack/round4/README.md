# The merge rule, round 4: the veils

Status: built behind two new values of `STREHL_PYRAMID_ONE_EXPOSURE`, `bounded` (the rule with two mends) and `room` (the
first mend alone, without the rule). Off is main's picture, `on` is round 3's. **`bounded` cures the nine veils, the purple
patch and the beetle's haze, but it misses lines V, V2, L and G**: no default. Brief: round 4 of lane `qf-joinblack`. Places are upright
master px. All three subjects are tuned on by now; a default needs one that nothing was tuned on.

## Dead before any build

- **A floor of the noise at the injected model.** The most frequent noise over the model is 1.00 in every one of the
  464 kept planes (182, 151 and 131), and under 0.98 in none (MEASURED, `qf-glintrule/gaps.py`): a floor changes nothing.
- **"A filled plane may win a middle size only if it shows detail over its true noise at the finest ones."** That
  evidence is 217 to 24,700 in the filled winners at the scarab's 311 glints and 148 to 41,000 at the dragonfly's nine
  veils (MEASURED on the copy, `apart.py`): they overlap wholly.
- **The same idea at the finest size alone**, as the review of `qf-glintrule` proposes (its part G: at the finest size
  glint cores show detail at 99 to 100 % of sites, three veil planes at 12, 6 and 0 %). Tried in the copy (`third.sh`):
  a filled place keeps today's noise from size 1 on unless its finest detail is over twice its true noise. It costs no
  glint. Alone it cures six of the nine veils and leaves 1706,2590, 2690,2874 and 2814,3428 as the rule has them. It does
  nothing for cause 2: the purple patch keeps 865 DN of green, the beetle's 5062,3605 keeps 6,088. **Not used:** room
  under the ceiling cures all nine, and with it this idea adds nothing that the copy can see.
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

## Cause 3, not mended: the hull holds a place at the least light of all planes (the lost lines)

The sizes come from different planes, and beside bright light their sum falls below the light of every plane. The hull
then holds the place at the least of them, and a held place is flat: its fine drawing is gone. In the copy (`floor.py`)
the sum lies under the least plane, in the middle of 14 px: at the lost hair by 190 DN today, 282 with the rule, 288
bounded; at the beads by 287, 762 and 315; at the seam it is 977 over it today, 2,052 under it with the rule and 472
under it bounded. MEASURED on the engine's own merge of today (`floor2.py`): 37 % of the green sites of the dragonfly's
window hold exactly the least light of all planes, 52 % of the beetle's, 53 % of the scarab's; 22, 37 and 32 % in the
quarter with the most fine structure. At dragonfly 2960,3570, the wing whose drawing is missing in every arm (the review
of `qf-glintrule`), it is 100 %. This is today's merge and not the rule's; the rule makes it worse at the three lines.

## Results by line

`bounded` is the new value. All on the kept windows, finished with the settings of the older arms (`run.py arms`); the
engine's bound is `min(rule, max(twice the finer sizes, true noise))`, which differs a little from the copy's.

| Line | Met? | Numbers |
| --- | --- | --- |
| V, dragonfly, the reviewer's measure | **no** | without the layer 2 added, 205 px (round 3: 9, 4,568 px): 2784,3266 and 3020,3098. With the layer 2: 2784,3266 and 1966,4584 |
| V, dragonfly, `veils.py` | **no** | with the layer 3 (2784,3266; 2777,3206; 1817,5557), without 2 (2784,3266; 3021,3098); round 3: 9 and 9 |
| V, scarab | **with the layer yes, without it no** | with: 0 (`veils.py`). Without: 2 of 90 px by both measures, 4324,5268 (+38) and 3726,4260 (+46). They are glow round glints that today without the layer has more of (+43, +60); round 3 without the layer has neither |
| V, beetle: none against round 3 | yes | 0 added by `veils.py`, against today too; the made veils are found (12 of 12). At 4345,4118 11 of 255 off the shot, round 3 22, today 36. His own `truth.py` knows no beetle |
| H2, 5062,3605 | **yes** | 7 of 255 off the shot (2 darker); round 3 18, today 19 |
| V2: 13 of 15 stay away | **no: 7** | by the reviewer's measure 7 of 15 stay away, 4,590 of 6,060 px (`truth4.py dragonfly "rule, no layer" "bounded, no layer"`) |
| P, 2392,4741 | yes, just | green 1,224 DN with the layer, 1,179 without; the shot 1,380, so 11 and 15 % under; round 3 538 and 513, today 1,192. The purple patch is gone by eye. A purple edge below it stays, as in today's |
| L, the three lost lines, 0.9 | **no** | of today's: hair 0.09 (round 3 0.18), beads 0.80 (0.19), seam 0.41 (0.20) |
| G, scarab with the layer | yes | 0 of 311 under 0.7, middle 1.01 |
| G, scarab without it: 8, 0.91 | **not met, 9** | 9 under 0.7 (round 3: 8), middle 0.91. A bound of 4 has 8 in the copy, and a patch 19 % too green |
| G, gold glints | yes by eye | 4137,4517 and 3960,4561 whole, with the layer and without |
| G, dragonfly without it: 0.84 | **no, by 0.01** | hair 0.84, ridge 0.83 of the shot's |
| N, flat clipped light, 0.10 | yes | 0.074 of one plane's noise (182 planes; off 0.442, round 3 0.073), `flat.sh` |
| N, beetle's noise, 0.57 | yes, at the limit | in filled light 0.570, round 3 0.569, today 0.392; glint cores 0.576, 0.563, 0.545 (merge, `noise3.py`, 1 is the model's noise) |
| O | yes in every value, the files' text differs | windows: today, round 3 and both without the layer 0 values off the program before this round on all three subjects; `bounded` and `room` card = processor, 0 off (12 comparisons). Three made stacks: light and picture 0 values off round 3's program, off, `long`, `on` and `on` with `colour`, card and processor (24), and card = processor in all seven arms (21). The files' hashes differ: this build carries a longer name (`-dirty`) in its text (ARGUED). Each comparison fails where it must (`arms.txt`, `made2.txt`) |

**What the two veils are.** 2784,3266 is the rule's own: round 3 has it as light (+38 there, +34 here, today -20), but it hid
in a larger patch of round 3 that was told as a whole. A plane 25 off, blurred and very bright (50,000 DN), wins the
finest size by a hair, and the light bridges a dark seam. None of the three mends cures it in the copy. 3020,3098 is the
missing layer's: today without the layer has it too. 2777,3206 is lighter than the sharp plane by 28 to 33, on a limit of 25
(round 3: 39 to 43). 1817,5557 is in round 3 as well (+28).

**What the bound costs against round 3:** four of today's veils that round 3 took away come partly back: 2123,4670
(today 44 lighter than the sharp plane, round 3 2, here 26 with the layer and 39 without), 2676,3144 (26, -11, 23), 2130,4053
(40, -7, 18 and 29), 1799,4149 (30, 4, 13 and 20). In the copy a bound of 4 does not mend that evenly (`looser.py`). Glints:
dragonfly under 0.7 15 with the layer and 24 without (round 3 13 and 20, today 29); beetle 6 and 3, as round 3.
At 4042,3826 the green smear beside a glint stays, as in round 3. At 3240,5550 (seen by the review: white light with a
purple rim over a dark bay) most of the purple goes, the white light over the bay stays. The price of no layer at
2960,3608 and 2981,3663, thin and red glints, is the layer's, and is the same with any rule.

**The three lost lines against the sharp planes** (the review): hair 0.80 to 0.49, beads 0.78 to 0.67, seam 0.31 to 0.22 of
the sharp plane's structure, today to round 3. The reason is cause 3.

## `room`: the first mend alone, without the rule

It is a value of its own (asked for by the root). It moves hardly anything: over 5 of 255 at 0.006 % of the dragonfly's
pixels, 0.15 % of the beetle's, 0.001 % of the scarab's (`apart2.py`); no glint, hair or ridge figure changes. By `veils.py`
the dragonfly has 0 patches changed by over 25: none of today's veils goes and none comes. The scarab and the beetle have none either, and the beetle's noise is today's (0.392).
So it is no gain by itself and no mend for the engine that everybody gets: today's merge ties far fewer planes.

## Suites

At the round's code (`40f743b20`, release, `--locked`): strehl-core library 1,018 passed, 13 ignored; strehl-gpu 15 passed with the
card's own tests; `pits-whole` 12 passed and the card's one passed (2 by-hand tests not run); `keep-window` 2 passed; the
shelf's 64 passed. Clippy: no warning in this round's lines. strehl-cli library, four runs of one program:

| Run | Passed | Failed | What failed |
| --- | --- | --- | --- |
| 1, no card ticket, other work on the card | 826 | 27 | the 13 known names, and 14 more, 13 of them with "GPU device lost" in their own message |
| 2 to 4, with a card ticket | 840, 839, 840 | 13, 14, 13 | the 13 known names; in the third run `m194c ... independent_actual_writer_layout_and_power` too |

**The fourteenth of the third run** is not explained. The same test has failed now and then on other branches, but with "the glint
layer is off"; here it says "a chunk is read into a new merge" (`merge_cmd.rs`, `finish_device_chunk_partial`), and it
passed in the two other ticketed runs. This round changed neither that function nor the test. Other tests of the program set the merge's switches
for the whole process, which could do it (ARGUED).

**The lost device of run 1 is no loss** (the message MEASURED, once in four runs; the reason ARGUED from the source, not
reproduced). The driver logged no reset. wgpu 30.0.1 asserts, when a poll finds the queue empty, that the finished submission
it read a moment before is at least the one waited for ("should be at least the wait submission index", 1717 and 1724).
`lost::wait` waits in slices. If a slice ends before the submission is done, and another thread's poll then empties the
queue, the first thread holds an old number and the assertion fails. `lost::wait` takes that panic for a lost device.
This round changed neither. A render whose threads share the device could meet it on a busy card. Not mended here.

## Places that chose a number (spent)

Dragonfly 2720,3514; 1670,1956; 2826,3564; 2824,3484; 2726,3584; 2722,2874; 1706,2590; 2690,2874; 2814,3428; 2392,4741;
2398,4743; 1844,5569; 2727,2656; 2745,2831; 1820,5552; 3155,4707; 3274,3108. Beetle 5062,3605; 4042,3826; 5294,3247
(4345,4118 was looked at, before it was taken off the list, and chose nothing). Looked at after the results, and nothing
was changed by them: dragonfly 2784,3266; 2777,3206; 3240,5550; 1817,5557; 3020,3098; 1966,4584; 2123,4670; 2676,3144;
2130,4053; 1799,4149; 2960,3608; 2981,3663; beetle 4185,3832; scarab 4324,5268; 3726,4260. Scarab 4137,4517; 3960,4561; 4316,5044;
4869,4976, and all 311 glints. The dragonfly's 1,087 and the beetle's 497 glints.

## Measures, fixed before the engine's pictures

- **H2:** the distance of the smoothed colour (2 px, the largest channel, of 255) from the single sharp shot, middle over a
  disc of 12 px at 5062,3605; and the same at 4345,4118 against round 3.
- **L:** the hair-and-ridge measure of `qf-glintrule/table.py` (green less its 1.5 px mean, 13 x 13 px, projected), over
  today's picture with the same layer setting; 0.9 or more.
