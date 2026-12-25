# Review of the pit floors' cure in the engine (qf-pitfit)

**Yes: this prototype may go to main behind its switch. One small change comes first: `fold.json` must
name the hidden check (`placebo`, `sums-64`), because today a placebo's fold calls itself the form.**
The merged source must then be built once and folded once against main's bytes: the program that all
figures come from calls itself "dirty". This is a yes to the code on main, not to a whole picture and
not to the form as a cure.

> Independent review of `impl/qf-pitfit` at 00b5c95d9 (base 916aaffac), 2026-12-25. Scripts and logs:
> `reviews/qf-pitfit/`. Program: the author's `strehl-p3.exe` (25cfcc7c), against main's (aef2186f). No
> build, no whole render, no timing. Windows: the three kept ones; folds of my own on a fresh copy of
> the scarab's. "Site" is a sample of the merge's grid, 2 x 2 px. The two beetles are "the beetle" and
> "the green scarab". My earlier rounds are in `reviews/qf-pitdiscs.md`.

## What must change, and when

| Before | What |
| --- | --- |
| main | 1. `fold.json` names the hidden check in its `pits` part, and the program says so on its last line. `Mended::write` does not know the check today |
| main | 2. One build of the merged commit, with one window folded by it and by main's program: no switch, the haze rule, card and processor |
| a whole picture | 3. Section 8 |
| anything but one marked recipe | 4. The mask's noise from the engine's own model (section 4) |
| the next engine check | 5. The tighter line of section 2 in place of the author's line A |

## 1. Unset is main: yes

**VERIFIED by reading.** With the switch unset three things are new: the variable is read and checked; a
stack asks one question that is false; a window's fold goes through a `match` whose last arm is main's
own call. `BandMerge`'s first read, the card's fold and the shader have no changed line. One function
got a wider visibility.

**MEASURED** (`myfold.py`, my copy of the scarab, `strehl window <copy> --on both --filled-by <its
build>`):

| Setting | main, card | main, processor | prototype, card | prototype, processor |
| --- | --- | --- | --- | --- |
| no switch | 4cf6c546 | 4cf6c546 | 4cf6c546 | 4cf6c546 |
| haze rule | cc9cb51a | cc9cb51a | cc9cb51a | cc9cb51a |
| haze rule, the new switch `off` | | | cc9cb51a | cc9cb51a |
| haze rule, `two-reads` (must differ) | | | refused | fba3386c |

So the check can fail. The form's fold is repeatable: my two folds and the author's have the same bytes.

**Left open.** The program names itself `57cfed1e0b15-dirty`. The committed source differs from that
commit by three lines (one more refusal, one loop written in another way). By reading, the loop does the
same. That the program holds exactly the committed source is UNVERIFIED. Hence change 2.

## 2. The engine is the replay: yes, and far closer than the line asked

**MEASURED against my own arrays of round 3** (`cmp1.py`, 300 px inside the cut edges):

| | Beetle | Scarab |
| --- | --- | --- |
| A, 99 % of the values within, DN | 0.033 | 0.095 |
| B, moved values: half and 99 % within, DN | 0.0001, 0.075 | 0.0099, 0.121 |
| C, over 5 DN off, in 10,000; farthest | 0.00; 11.4 DN | 0.03; 13.5 DN |
| D, mask, 99 % within; the means | 0.0002; equal | 0.0010; 0.00002 apart |

These are the author's own figures. They must be: my arrays and the lane's are equal.

**A sharper test.** I wrote the form anew from its page alone, in 64 bits, on the bench's replay of the
merge (`spec3.py`, `spec4.py`). It shares no line with the lane's script or with the engine.

| Engine against that | Beetle | Scarab |
| --- | --- | --- |
| 99 % of all values within | **0.0010 DN** | **0.0009 DN** |
| 99 % of the moved values within | 0.0028 DN | 0.0015 DN |
| mask, 99 % within | 0.0000 | 0.0000 |
| values over 2 DN off | 687 of 11.9 million | 235 of 5.1 million |
| farthest | 25.6 DN | 20.9 DN |

The few far ones have one cause, told in section 3.

**Is line A loose enough to hide a wrong number?** Alone, yes. With B, C and D, nearly never. I made the
form with one number wrong, 26 times on the scarab, and held each against the engine's fold by the
author's four lines (`cmp2.py`):

- **Caught by several lines:** key 0.6 for 0.7 (A 130 DN), 0.20 for 0.25 (6.3), 0.4 for 0.5 (39); power
  8 for 16 (267); allowance 0.45 (47) and 0.4 (100); width 0.15 (80); pedestal 10 (3.5); excuse 0.4
  (3.4), excuse at one size (3.5); light of three sizes (1.9); 1/10,000 for 1/1000 (16); range 5 to 12
  (2.9) and 6 to 11 (3.6); growth 3 for 4 (52); 0.6 to 1.1 for 0.5 to 1 (6.3); noise 0.44 for 0.40 (5.4)
  and 0.5 (13); three blurs for four (20); step 5 left out (288). Even noise 0.404 for 0.400 fails
  (0.57).
- **Caught by C alone:** the evidence ramp 2 to 6 for 2 to 8 (A 0.10, C 1.9); noise 1.9 for 1.8 (A 0.10,
  C 1.5); 0.0009 for 0.001 (A 0.21, C 18).
- **Passes all four lines on the scarab though it is wrong: the evidence ramp 2 to 7, and 2 to 7.5.** On
  the beetle 2 to 7 fails A by a hair (0.193 against 0.18) and 2 to 7.5 passes. There 0.0009 and noise
  1.9 pass too.

So the author's lines would have let a somewhat wrong end of the evidence ramp through. The engine does
not have one: against my form that ramp would show as 0.03 to 0.19 DN, and the engine is at 0.001.

**For the next check** use the form on the bench's replay, and ask for 99 % within 0.01 DN. That catches
the ramp at 7.5. A guard of 0.0009 would still pass it on the beetle (0.003 DN).

## 3. The 32-bit sums: right, with one side effect elsewhere

**The shift is exact. VERIFIED by reading and by a copy of the arithmetic** (`sums.py`). A sum is
multiplied by a whole power of two. That loses nothing unless the old sum falls below what an f32 can
hold, which takes a new plane some 2^126 times greater.

**What a far smaller plane loses. DERIVED, then MEASURED.** A plane under about 2^-24 of the greatest is
rounded away. It could have moved the quotient by about 1 part in 10^7 of its band at most. 182 planes,
weights over spans of 2^10 to 2^900, in rising, falling and mixed order, bands of 30,000 DN: farthest
0.036 DN. A hundred small planes before and after a great one: the same answer to six figures. The
author's two folds differ by at most 0.08, 0.25 and 0.53 DN, on lights of 100,000 DN and more.

**Can the form's answer change where a small plane should have counted?** Not by the sums. "Is anybody
let in" stands on the greatest factor, which is kept apart from the sums.

**The side effect. MEASURED** (`where.py`). The *factor* of a plane is an f32 also in the check
`sums-64`, so that check cannot see it. Where every plane that has a weight has a factor smaller than an
f32 can hold, the engine sees no plane and takes the mean. In full 64 bits a tiny quotient remains. All
sites of the scarab that are over 2 DN off lie beside such places (chance would give one in ten). 235
values of 5 million: harmless. But the author's sentence "32 bits are enough" is shown for the sums
only.

**A weakness of the form that this shows, not of the build.** The guard of 1/1000 counts planes that
have **no weight** at that place. At 2 px on the scarab 2.9 % of the places are let in by a plane that
adds nothing, and the light is then made of planes the form had refused, or is the mean. Asking the
guard of weighted planes only moves 0.09 % of the scarab's values by over 5 DN (farthest 182) and 0.06 %
of the beetle's (156). So it is small. It belongs to the pit lane, which is working on that guard.

## 4. The project's rules

- **No volume of aligned frames: kept.** VERIFIED by reading; the program's own figure is 330 bytes a
  site for 131, 151 and 182 planes alike. Nothing held has a plane index.
- **Storage: kept.** Planes are decoded again and dropped; sums are f32. The weights of one plane are
  f64 scratch.
- **Statistics only over the decoded area: kept, ARGUED.** The form takes no statistic of a whole
  picture. Its widest look is local. The averaging gate's thresholds are those of the first read, and of
  the whole render in a window. The filters and their borders are today's.
- **One injected noise model: broken, and not by a little where lights were fused.** The author says so
  too.

**What the engine's own model gives. MEASURED** (`noise.py`, 25 planes of each window). The merge gets a
variance for every plane and site. For plain exposures it is 0.202 DN^2 a DN for the mean of two greens,
so 0.404 for one site, and about 1.8 at no light. The hand's 1.8 + 0.4 v is therefore this camera's
model at this gain, to 1 %. But where a plane's light comes from a shorter exposure the engine's
variance is greater: up to 8 times on the beetle, 50 on the dragonfly and 80 on the scarab. The hand's
formula does not know it.

**The mask rebuilt with the engine's variance** of the darkest and the brightest plane (`spec4.py`):

| | Beetle | Scarab |
| --- | --- | --- |
| spread by the engine over spread by hand, at the brightest plane: half, 99 % of the sites | 1.00, 2.84 | 1.00, 9.15 |
| the mask acts on (hand, engine) | 0.407, 0.403 | 0.666, 0.663 |
| the mask is over 0.05 off on | 2.6 % of the sites | 6.5 % |
| the light is over 5 DN off on | 0.9 % of the values | 4.2 % |

On the beetle 21 % of the sites lie within 16 sites of a fused light, and nearly all of the light's
change is there (3.9 % of the values against 0.007 % farther off). I looked at the scarab where the two
pictures differ most (4140,5112; 4140,4984; 4140,4728), each px enlarged three times: I see no
difference that matters (`own-noise-scarab.png`: today, the hand's, the engine's). So it is a debt of
principle and of other cameras and gains, not a fault one sees here. At another gain the hand's numbers
are simply wrong, and noise wrong by a tenth already moves 1 % of the values by over 5 DN. **The engine
has the variance in hand in the first read. It needs two more planes: the variance beside `lo` and
beside `hi`.**

## 5. The refusals: closed, 31 tries

**MEASURED** (`refuse.py`, `rec.py`; every one with the program, each exit code 1, nothing was folded).

- **Window:** card; no `--on` (the card is the default); both; no haze rule; `relative`; `--without
  haze`, `gate`, `clamp`, `lift`; finest size 1; other contrasts; coarse mean; `--winner`; the values
  `two`, empty and `Two-Reads`; the word `pits` as a switch; the check without the switch; the check on
  the card.
- **Stack:** the variable; with the card off; with blanks round the value; with the estimator; with the
  variable's name in small letters (Windows takes it as the same name). `off` goes on to the next step,
  as it must. My try with `--keep-window` stopped at a missing argument of mine; by reading, the same
  line refuses it.
- **Recipe:** `pits = "two-reads"` under `[merge]` with the right identity of the files, with and
  without `--recipe-check`: refused. Under `[engine.settings]`: refused, wrong place. `Two-reads`:
  refused.
- **Follow, whose last step is a stack:** it starts the same program with `stack`, so the same line
  stops it (VERIFIED by reading; the run stopped earlier, for want of a capture).
- **Desktop:** VERIFIED by reading. It takes every `STREHL_` name out of the engine's environment,
  passes no recipe, and never names this switch.

Two small things. Blanks round the value are taken in a window (`" two-reads "` gave the form's bytes).
And research programs that fold without the merge's preflight (`strehl-common-input`, `common-stack`,
the examples) pass over the switch in silence. No normal build carries them.

**The one hole is in the record, not in the refusals.** `--pits-check placebo` writes a `fold.json` that
has `STREHL_PYRAMID_PITS=two-reads` in force and not a word of the placebo (VERIFIED on the author's own
beetle placebo). Two folds with the same recipe and other bytes are how a control becomes evidence by
mistake.

## 6. What rests on the replay's word

- **Line 6, noise.** The noise itself is my replay's, drawn with the weights held. Since the engine is
  the replay to 0.001 DN, I accept it for these two windows (DERIVED). Not covered: other planes chosen
  because of the noise, a darker subject, another gain.
- **The refused floor's twelve things: four seen, eight not.** The four lie on one window. The eight lie
  on two subjects of which no window is kept. They are sparks and hairs that a cure of this kind has
  taken away before. For a whole picture that means: **no word yet on whether this form takes sparks or
  hairs from those two subjects.** Two of 269 thin things on the scarab lose over a tenth, and some made
  hairs beside glints fall to two thirds. A window of each subject must be filled and read before a
  whole picture of either is shown. A whole picture of the beetle or the scarab does not need them.
- **All judged sites lie in three windows.** Bare ground beside the animal, antennae against black and
  the picture's own border are not in the evidence.
- **The bounds that the engine fails, it fails as the replay did:** foreign light on the dragonfly
  (1.050 and 1.155 % for 0.960 and 1.044), new weave on 140 of 672 glints of the scarab. The build adds
  nothing to them and mends nothing.

## 7. The scarab's five places: the form, not the build

**MEASURED** (`cmp1.py`, 24 px round each place). Engine and my replay give the same mean light and the
same spread at all five, and differ at the farthest by 0.44 DN (3950,3940, which lies 24 px from the cut
edge), 0.05 (4484,5320), 0.09 (4371,4937), 0.01 (4290,4640) and 0.04 (4500,4720). In round 3 I found the
first three mended in part and the last two left, in the replay. The author's eye finds the same in the
engine. At 4290,4640 and 4500,4720 the form hardly changes the light (497 to 498 DN, 867 to 816).
Nothing in the engine can mend that. It is the pit lane's.

## 8. What must be true before one whole render

ARGUED from the code. Each can be shown on a window or on a made stack, before any 31 GB.

**The same planes twice**

1. Both reads take the same planes, in the same order, with the same placement, resampler, exposure
   gains, highlight groups, glint patches, defect repair and refused planes. Show it: a hash of each
   prepared plane in both reads, equal, on a stack that has highlight groups and a plane that is not
   placed.
2. Weights, noise floors (`beta`) and variances are worked out by the first read's own functions. Show
   it: a second read with all factors 1 and the mask 1 gives today back, on **real** planes and in
   halves. The author's test does it on a made stack only, to 0.02 DN.
3. The halves are joined before `most`, `lo`, `hi`, the means and the thresholds are taken.

**Memory**

4. The first read's sums, 8.5 GB, are let go before the second read's are made. Today they are not: the
   window holds both, and `PitRead::new` copies `lo` and `hi`. Take them instead of copying.
5. The decoders and the read-ahead of the first read have ended before the second starts, and their
   buffers are counted once.
6. The peak is measured first on the greatest window, first read, hand-over, second read and finish
   apart. It is then scaled by sites. The render's guard of 10 GB free memory stays on.

**What comes after the merge**

7. All that runs behind the merge gets the new light, or is refused by name: the glint layer, region
   repair and the region-only render (they fold parts anew, by today's rule), restoration with its
   references and noise maps, calibrated fusion, the guide's tones, the depth map, the `n_eff` map,
   `--keep-window`. Refuse in the first version all that is not looked at.
8. The averaged-share lines, and any map of weights, say that they tell of the first read.
9. The colour preview pass, which writes nothing, does not read twice.

**The refusals and the records**

10. The preflight opens for this one route only: `stack`, on the processor's fold. Under the card's
    fold, `auto` included, it must refuse, not fall back in silence.
11. The switch is part of every cache's key, and a placebo or a check never reaches a master. The
    picture carries the marks NOT CLEARED and NOT TIMED.
12. Unset, a stack is main's byte for byte. A small stack can show it, both folds. It must be shown
    again: until now `stack` had no changed line behind its refusal.

**The answer**

13. The whole render, cut to the window's place, equals the window's fold inside the cut edges, by the
    line that today's own window meets. This is the check that makes the whole picture mean anything.
14. The mask is written beside the master, so that a flat floor can be asked "did it act here?".
15. The form is the one meant to be judged. The pit lane still moves the guard and the 2 px part. A
    render of a form that is about to change is spent for nothing.

16. My conditions of round 3 still stand, and none is met by this build: weave on at most 1 % of the
    glints, a guard that fades, a window nothing was tuned on, a third subject.

## What I did not check

- The dragonfly with a form of my own: it would pass 6 GB. The author's figures stand alone there.
- The engine's tests. I read them and ran none; no build was made.
- The reviewer's lines on the engine's folds, which the author ran again with my scripts. Sections 2 and
  7 make them near certain for two windows.
- Any time or cost of the second read. The card's plan was read, not tried.
- The session fusion's refusal: it stands behind a feature that no normal build has.
