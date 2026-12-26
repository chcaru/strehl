# The merge rule, round 4: the veils

Status: one new value of `STREHL_PYRAMID_ONE_EXPOSURE` came out of this round, **`untied`: round 3's
rule, with room at the top of the weight scale, so that strong planes do not tie.** Off is main's
picture, `on` is round 3's. No default. Two values were built, measured and taken out again: `bounded`
(`untied` and a bound in filled light) and `room` (the room without the rule). Their code is in commit
40f743b20. This record keeps what they measured. The arm that stayed was found by the review
(`reviews/qf-joinblack-round-4.md`, part G); nobody had made it here.

Brief: round 4 of lane `qf-joinblack`. Places are upright master px. All three subjects are tuned on by
now.

**In short, `bounded`:** it cures the nine veils of the dragonfly, the purple patch and the beetle's
haze, and misses four of the lines fixed for it (V, V2, L, G). At 85 places that nobody had named it was
better than round 3 at 9, alike at 62 and **worse at 14** (the review's blind look). The room cures the
veils. The bound cures the patch and the haze, and costs more than that.

## Dead before any build

- **A floor of the noise at the injected model.** The most frequent noise over the model is 1.00 in
  every one of the 464 kept planes (182, 151 and 131), and under 0.98 in none (MEASURED,
  `qf-glintrule/gaps.py`): a floor changes nothing.
- **"A filled plane may win a middle size only if it shows detail over its true noise at the finest
  ones."** That evidence is 217 to 24,700 in the filled winners at the scarab's 311 glints and 148 to
  41,000 at the dragonfly's nine veils (MEASURED on the copy, `apart.py`): they overlap wholly.
- **The same idea at the finest size alone**, as the review of `qf-glintrule` proposes (its part G: at
  the finest size glint cores show detail at 99 to 100 % of sites, three veil planes at 12, 6 and 0 %).
  Tried in the copy (`third.sh`): a filled place keeps today's noise from size 1 on unless its finest
  detail is over twice its true noise. It costs no glint. Alone it cures six of the nine veils and
  leaves 1706,2590, 2690,2874 and 2814,3428 as the rule has them. It does nothing for cause 2: the
  purple patch keeps 865 DN of green, the beetle's 5062,3605 keeps 6,088. **Not used:** room under the
  ceiling cures all nine, and with it this idea adds nothing that the copy can see.
- **A share of the extra noise left in** (3, 10, 30 %): the scarab without the layer has 43, 99 and 179
  glints under 0.7 against 8 (copy, `first.sh`).

## The copy

`sim.py` is the fold's choice of planes in Python, on the kept planes: pooled evidence, floor, weight,
weighted base, the pull to the mean, the hull; without the lift of the site planes. Against the engine's
own merge of today, green: off by 1.5 to 2.2 DN in the middle (median light 34 to 108), 14 to 24 at 90
%. Its scarab tops are the engine's (0.92 and 8 of 311 under 0.7 with the rule and no layer). `trace.py`
and `told.py` say what every plane shows at a place.

## Cause 1: the weights' ceiling (all nine veils of the dragonfly)

A weight is `(evidence / 256)` to the power 8 at the four finest sizes, and its logarithm is cut off at
80 (`WEIGHT_LN_MAX`): from an evidence of 5.6e6 on, planes tie and are averaged. Under the rule filled
planes get there. At 2720,3514 the planes at the ceiling go from 27 to 74 of 151 at size 3 and from 21
to 112 at size 4: the average of 112 planes, blurred ones among them, is the veil. Today's merge ties
planes there too, but fewer.

**Mend:** from size 2 on the weights are measured from a reference 24 times higher (`ROOM`). The ratios
between planes stay; the tie moves to 1.3e8 (the most at sizes 2 to 4 of the traced places of the three
stacks: 2.7e7). At the other end planes tie under 3.7 times their noise power, before under 2.1 (the
review corrected the first number). So the room moves the weights of every stack: **`untied` changes a
stack without a shorter exposure too, which `on` does not**, by at most 0.13 of one plane's noise on the
review's made planes, and under a third of it in this lane's test.

## Cause 2: a plane about ten off wins a middle size (purple patch, the beetle's haze)

A filled plane shows much at one size, with the long exposure's small noise, and less than the sharp
plane at the finer ones. **Mend, the bound:** in filled light a size adds to a plane's evidence at most
as much as its finer sizes already give (twice their pooled evidence, the fold's own ratio), and never
less than with its true noise.

**The bound was chosen at 2 before line G was looked at in the engine**, on two grounds: it is the
number the fold already pools with, so no new one; and in the copy it brings the purple patch
(2392,4741) to 1,410 DN of green against the sharp plane's 1,462, and 5062,3605 to 3,696 against 3,781.
In the copy a bound of 1 loses a gold glint (3960,4561), a bound of 4 leaves the patch 19 % too green.

## Cause 3, not mended: the hull holds a place at the least light of all planes (the lost lines)

The sizes come from different planes, and beside bright light their sum falls below the light of every
plane. The hull then holds the place at the least of them, and a held place is flat: its fine drawing is
gone. In the copy (`floor.py`) the sum lies under the least plane, in the middle of 14 px: at the lost
hair by 190 DN today, 282 with the rule, 288 bounded; at the beads by 287, 762 and 315; at the seam it
is 977 over it today, 2,052 under it with the rule and 472 under it bounded. MEASURED on the engine's
own merge of today (`floor2.py`): 37 % of the green sites of the dragonfly's window hold exactly the
least light of all planes, 52 % of the beetle's, 53 % of the scarab's; 22, 37 and 32 % in the quarter
with the most fine structure. At dragonfly 2960,3570, the wing whose drawing is missing in every arm
(the review of `qf-glintrule`), it is 100 %. This is today's merge and not the rule's; the rule makes it
worse at the three lines.

## `bounded`: results by line

All on the kept windows, finished with the settings of the older arms (`run.py arms` of that commit).
The engine's bound was `min(rule, max(twice the finer sizes, true noise))`, a little unlike the copy's.

| Line | Met? | `bounded` | Round 3, today |
| --- | --- | --- | --- |
| V dragonfly, `truth.py`, no layer | no | 2 added, 205 px | 9, 4,568 px |
| V dragonfly, `veils.py` | no | 3 with the layer, 2 without | 9 and 9 |
| V scarab with the layer | yes | 0 | |
| V scarab without it | no | 2 of 90 px | 0 |
| V beetle against round 3 | yes | 0; 4345,4118: 11 of 255 off | 22, 36 |
| H2, 5062,3605 | yes | 7 of 255 off the shot | 18, 19 |
| V2: 13 of 15 stay away, `truth.py` | no | 7 stay | |
| P, 2392,4741, green with the layer | yes | 1,224 DN; the shot 1,380 | 538, 1,192 |
| P without the layer | yes | 1,179 | 513 |
| L, hair, beads, seam: 0.9 | no | 0.09, 0.80, 0.41 of today's | 0.18, 0.19, 0.20 |
| G scarab with the layer | yes | 0 of 311 under 0.7, middle 1.01 | |
| G scarab without it: 8 | no | 9 under 0.7, middle 0.91 | 8 |
| G gold glints, by eye | yes | whole, with the layer and without | |
| G dragonfly without it: 0.84 | no | hair 0.84, ridge 0.83 | |
| N flat clipped light: 0.10 | yes | 0.074 | 0.073, 0.442 |
| N beetle's filled light: 0.57 | yes | 0.570 | 0.569, 0.392 |
| O | yes | see below | |

- **V:** without the layer 2784,3266 and 3020,3098; with it 2784,3266 and 1966,4584. By `veils.py`
  2784,3266, 2777,3206 and 1817,5557, without the layer 2784,3266 and 3021,3098. The scarab's two are
  4324,5268 and 3726,4260, glow round glints. `truth.py` knows no beetle. 12 of 12 made veils are found.
- **P:** the purple patch is gone by eye. A purple edge below it stays, as in today's.
- **O, for `bounded` and `room`:** card and processor alike on the three windows (12 comparisons) and
  three made stacks (`arms.txt`, `made2.txt`).

## What the bound cost against round 3

- **It lost two whole lit things**, and this lane had not seen it: dragonfly 2828,3106 and 2834,3014,
  beside the brightest blue. The sharpest plane has 7,105 and 8,912 DN of green, round 3 7,074 and
  8,840, `bounded` 1,557 and 684, today 1,464 and 720 (the review).
- **A broad smooth light fell back.** "Twice" is only the ratio with which the fold pools sizes, and no
  property of light. On the review's made planes a smooth light 3 to 20 px wide at 60,000 DN keeps 0.50
  to 0.75 of its top; with `on` 0.93 to 0.95; today 0.26 to 0.41. On the windows, 5 of 44 broad bright
  areas of the dragonfly, 6 of 41 of the beetle and 2 of 33 of the scarab lost over 0.05 of the sharp
  plane.
- **Of the 11 veils that round 3 takes from the dragonfly with the layer, 4 came back**, and 5 of 11
  without it (the review's measure, `truth5.py`): 2123,4670, 2676,3144, 2130,4053, 2818,3724, and
  1799,4149 without the layer. Where the bound holds a plane down to its true noise the fold weighs it
  as today, and today's glow returns.
- It lost 19 fine lines of the dragonfly to round 3 and won 3, and lost 2 of the beetle.
- Glints under 0.7: dragonfly 15 with the layer and 24 without (round 3 13 and 20, today 29); beetle 6
  and 3, as round 3.
- **At new places it was worse than round 3**, not alike: 14 of 85 against 9.

At 4042,3826 the green smear beside a glint stayed. At 3240,5550 most of the purple went and the white
light over the bay stayed. The price of no layer at 2960,3608 and 2981,3663, thin and red glints, is the
layer's, and is the same with any rule.

**The three lost lines against the sharp planes** (the review of `qf-glintrule`): hair 0.80 to 0.49,
beads 0.78 to 0.67, seam 0.31 to 0.22 of the sharp plane's structure, today to round 3. The reason is
cause 3.

## `room`: the first mend alone, without the rule

It moved over 5 of 255 at 0.006 % of the dragonfly's pixels, 0.15 % of the beetle's and 0.001 % of the
scarab's (`apart2.py`; the review, away from the window's sides, finds none on the beetle). No glint,
hair or ridge figure changed, no veil went or came. Today's merge ties far fewer planes. It was no gain
and is gone.

## `untied`: the rule with the room, and without the bound

One line of code from `bounded`, and the best arm of the round. The figures of this table are the
review's, on the three windows with the glint layer (its part G). They hold for this value: its finished
windows equal the review's arrays, 0 values off on all three subjects, with the layer and without, and
card = processor (MEASURED, `run.py arms`).

| Against round 3 | `untied` | `bounded` |
| --- | --- | --- |
| Scarab, px off by over 25 of 255 | 0 | 4,302 |
| Beetle, the same | 0 | 4,018 |
| Dragonfly, the same | 14,165 | 29,128 |
| Dragonfly, patches nearer the sharp plane | 10 (5,852 px) | 19 (5,902 px) |
| Dragonfly, patches farther from it | 3 (854 px) | 27 (4,627 px) |
| Dragonfly, veils added; today's that come back | 1; 0 | 1; 4 |
| Dragonfly, fine lines lost, won | 9, 0 | 19, 3 |
| Blind, 85 places: better, alike, worse | 8, 73, 4 | 9, 62, 14 |

- **It cures the nine veils.** The one it adds to today's is 2777,3206, a thin dark seam that light
  bridges; `on` and `bounded` have it too. The two lit things at 2828,3106 and 2834,3014 stay whole.
- **It costs** nine fine lines of the dragonfly that `on` keeps, all round 2700,3500.
- **It changes stacks without a shorter exposure**, a little (cause 1). `on` does not.
- **It does not cure** the purple patch at 2392,4741, the beetle's haze at 5062,3605, or the three lost
  lines. The patch is a matter for that photograph's recipe: today's picture laid back there. The lines
  are the hull's, and another lane's.
- **O:** off and `on` have 0 values off the program before this round, on the three windows (with the
  layer and without) and on three made stacks: light and picture, off, `long`, `on` and `on` with
  `colour`, card and processor (24 comparisons). Card = processor in all seven arms (21). Each
  comparison finds the arms that must differ. The picture files differ in the `Software` tag alone (the
  review, on a stack of its own).

## A subject that nothing was tuned on

**The second beetle**, 181 planes, each with a shorter exposure. One window of 1,600 px round 3200,5000,
chosen by a rule that was written before the picture was looked at: the square with the most separate
glints of an older render, 706 (`fresh-place.py`). `fresh.py` opens it, finishes today, `on` and
`untied`, with the glint layer and without, and draws them through Develop.

- **`untied` is `on` here.** They differ at 87 % of the values, but as shown by at most 1 of 255, with
  the layer and without (MEASURED).
- **Against today**, `on` and `untied` differ by 20 of 255 or more at 0.35 % of the pixels, in 155
  places. By measure (`fresh.py measure`) no patch of 25 px changes its colour by over 25 of 255 in any
  arm: no veil comes and none goes. Ten made veils are found in ten of ten, twice.
- **Blind**, a fresh judge, 20 places by a rule, the sharpest plane beside them. **The rule** against
  today: better 5, alike 12, worse 3. This is a result for the rule and not for `untied`: the two forms
  have the same votes, alike 20 of 20 against each other. With the layer it is better 4, alike 6, worse
  0; without it 1, 6 and 3. The three that lose, 3692,5119, 3577,5576 and 2899,4514, are bright things
  without the glint layer beside today with it: a greener rim, a whiter core. At the last two that is
  the layer's absence and not the rule's (the review, squares of 16 px): the rule lies 8.7 and 8.8 of
  255 off the sharp plane without the layer, today 12.2 and 11.8, and both 4.3 and 2.6 with it. **At
  3692,5119 all arms are alike near the point (5.4 to 5.5), so that vote is not explained.** The judge
  found the blurred picture 3 of 3 times. Of three places shown twice, one was judged alike once and not
  the other time: that is the noise of these votes.

**What this cannot show.** That `untied` cures anything on a new subject: there is no veil here to cure,
so it only shows that it does no harm at one place. Twelve of the 32 planned places could not be drawn,
because `on` and `untied` differ nowhere as shown. It is one window, not a whole picture; the judge is a
model; the subject is a beetle again, and the veils were seen on the dragonfly. A default needs a
subject that has veils and that nothing was tuned on, and rule 51's timings.

## Open: before `untied` could replace `on`

The list is the review's (its round 5).

1. A subject that has veils under `on`, and on which nothing was tuned: `untied` must take them away and
   add none.
2. The owner's look at the nine weaker lines of the dragonfly round 2700,3500, beside the sharp planes.
3. A real stack without a shorter exposure, which `untied` changes and `on` does not.
4. One whole dragonfly render.
5. Rule 51's timings, and the owner's word for any default.

## Suites

**The merged head** (main 44cb57f46 merged in; release, `--locked`): strehl-cli library, two runs with
a card ticket, **866 passed, 0 failed**, 39 ignored in both, no lost device; `pits-whole` 12 passed and
the card's one passed (2 by-hand tests not run); `keep-window` 2 passed. On two made stacks, card and
processor: unset and `long` have main's bytes (the program of 3b8b01912; 8 comparisons, light and
picture), `on` has round 3's (4), and card = processor in every arm, `untied` too; `untied` differs from
unset on both. Clippy: no warning in this lane's lines.

One merge before, at main 9429f3160: strehl-core library 1,018 passed, 13 ignored; strehl-gpu library 20
passed and its own test files 33 passed, all on the card. Nothing under those two crates changed between
the two merges. Not run: the four timings and the tool that fills the card. The files of strehl-gpu had
not been run in the rounds before.

**A test for the rule on the card is new:** `one_exposure_folds_bit_identically` (`strehl-gpu`,
`tests/fold.rs`, needs a card) folds a small made stack unset, with `on` and with `untied`, at twelve
planes and at four: every total and the finished planes are the processor's, and each form gives another
picture than the one before it.

The strehl-cli library reads `experiments/m194e-joint-pupil`: in a sparse checkout without that folder
five `m194f_independent` tests fail. They did here at first; with the folder they pass.

**The program with `untied`** (release, `--locked`): strehl-core library 1,018 passed, 13 ignored;
strehl-gpu 15 passed with the card's own tests; `pits-whole` 12 passed and the card's one passed (2
by-hand tests not run); `keep-window` 2 passed; strehl-cli library, two runs with a card ticket, 840
passed and the 13 known names failed in both; the shelf's 64 passed. Clippy: no warning in this round's
lines.

**The program with `bounded` and `room`** (40f743b20): strehl-core library 1,018 passed, 13 ignored;
strehl-gpu 15 passed with the card's own tests; `pits-whole` 12 passed and the card's one passed (2
by-hand tests not run); `keep-window` 2 passed; the shelf's 64 passed. Clippy: no warning in this
round's lines. strehl-cli library, four runs of one program:

| Run | Passed | Failed | What failed |
| --- | --- | --- | --- |
| 1, no card ticket, other work on the card | 826 | 27 | the 13 known names and 14 more |
| 2 to 4, with a card ticket | 840, 839, 840 | 13, 14, 13 | the 13 known names, and one more in run 3 |

13 of the 14 more of run 1 have "GPU device lost" in their own message. The one more of run 3 is `m194c
... independent_actual_writer_layout_and_power`.

**The fourteenth of the third run of `bounded`'s program** is not explained. The same test has failed
now and then on other branches, but with "the glint layer is off"; here it says "a chunk is read into a
new merge" (`merge_cmd.rs`, `finish_device_chunk_partial`), and it passed in the two other ticketed
runs. This round changed neither that function nor the test. Other tests of the program set the merge's
switches for the whole process, which could do it (ARGUED).

**The lost device of run 1 is no loss** (the message MEASURED, once in four runs; the reason ARGUED from
the source, not reproduced). The driver logged no reset. wgpu 30.0.1 asserts, when a poll finds the
queue empty, that the finished submission it read a moment before is at least the one waited for
("should be at least the wait submission index", 1717 and 1724). `lost::wait` waits in slices. If a
slice ends before the submission is done, and another thread's poll then empties the queue, the first
thread holds an old number and the assertion fails. `lost::wait` takes that panic for a lost device.
This round changed neither. A render whose threads share the device could meet it on a busy card. Not
mended here.

**`flat-light.rs` belongs to 40f743b20.** It is the review's evidence for the bound's limit, calls what
is gone from the code since, and does not build against a later head.

## Places that chose a number (spent)

Dragonfly 2720,3514; 1670,1956; 2826,3564; 2824,3484; 2726,3584; 2722,2874; 1706,2590; 2690,2874;
2814,3428; 2392,4741; 2398,4743; 1844,5569; 2727,2656; 2745,2831; 1820,5552; 3155,4707; 3274,3108.
Beetle 5062,3605; 4042,3826; 5294,3247 (4345,4118 was looked at, before it was taken off the list, and
chose nothing). Looked at after the results, and nothing was changed by them: dragonfly 2784,3266;
2777,3206; 3240,5550; 1817,5557; 3020,3098; 1966,4584; 2123,4670; 2676,3144; 2130,4053; 1799,4149;
2960,3608; 2981,3663; beetle 4185,3832; scarab 4324,5268; 3726,4260. Scarab 4137,4517; 3960,4561;
4316,5044; 4869,4976, and all 311 glints. The dragonfly's 1,087 and the beetle's 497 glints.

## Measures, fixed before the engine's pictures

- **H2:** the distance of the smoothed colour (2 px, the largest channel, of 255) from the single sharp
  shot, middle over a disc of 12 px at 5062,3605; and the same at 4345,4118 against round 3.
- **L:** the hair-and-ridge measure of `qf-glintrule/table.py` (green less its 1.5 px mean, 13 x 13 px,
  projected), over today's picture with the same layer setting; 0.9 or more.
