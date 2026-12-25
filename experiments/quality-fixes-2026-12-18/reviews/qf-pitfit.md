# Review of the pit floors' cure in the engine (qf-pitfit)

**Yes: this prototype may go to main behind its switch. One small change comes first: `fold.json` must
name the hidden check (`placebo`, `sums-64`), because today a placebo's fold calls itself the form.**
The merged source must then be built once and folded once against main's bytes: the program that all
figures come from calls itself "dirty". This is a yes to the code on main, not to a whole picture and
not to the form as a cure.

Step 2, the whole render on the processor, and step 3, the form of round 4 in the engine with a fix of a
fault in main, were reviewed later: see the last two parts, "Step 2" and "Step 3".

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

## Step 2: the whole render on the processor

**Yes: step 2 may go to main behind its switch. Yes, one whole render of a real stack is worth it as the
code stands. One thing must change first, in the script and not in the engine: `whole.py` starts at 27
GB of free memory, and a real stack needs about 45 GB for the scarab and about 50 GB for the beetle, or
the guard stops it.** Nothing in the engine has to change before either.

> Independent review of `cd7ff7dfa..d45fa8726` on `impl/qf-pitfit` (code `64e516c58`), 2026-12-25.
> Program: the author's `strehl-s2.exe` (SHA-256 `17e99c7d`, calls itself `64e516c5817b`), against
> main's (`39a6f7324a6d`). No build, no whole render of a real stack, no fold on the card, no timing.
> All runs are my own on copies of the author's made stacks and on a fresh copy of the scarab's kept
> window, unless marked. Scripts and logs: `reviews/qf-pitfit/step2/`. Planes are counted from 1 here.
> The engine's sentences count from 0.

### What should change, and when

| Before | What |
| --- | --- |
| a whole render | 1. The start line of memory in `whole.py` (answer 9). `ROOM` asks for 40 GB of commit, but the driver's `START_GB` stays 27 and its guard stops at 10 |
| the picture is judged | 2. Compare the lines `tone`, `tone ground key`, `gamut`, `glint layer` and `detail` of the two logs. If they differ, judge from the two masters under one look (answer 7) |
| the form is judged | 3. The pit lane says that this is the form it wants looked at. Conditions 15 and 16 stand |
| any time | 4. One line of code: the second read should assert that the number of planes it noted is the number the merge holds. I found no way in which they differ |
| any time | 5. The sentence for a short exposure that is gone should say so. Today it says "came out otherwise" |

### The nine answers

**1. The sixteen conditions.** I accept 1 to 5, 7, 8, 10, 11 and 14 as met. 12 is met on the processor
by my own runs. On the card I have only the author's word. 9 is now met by a run (answer 4). 6 is met in
part, and the figure drawn from it is too low (answers 3 and 9). 13 is met on made stacks. 15 and 16 are
not met, as the author says.

On condition 2, MEASURED: a neutral second read of the scarab gives today's fine sizes back within
0.0625 DN, the author's figure. The light of that fold is not today's (over 1 DN off on a quarter of the
values). That is not a fault. The neutral check leaves the mask and the form's rule for the colour
differences at work, by the code. So the check is of the levels, not of the picture, and the record
should say it.

**2. Both reads: yes, it stops.** MEASURED (`t-break.py`, `t-30.py`). The file was exchanged after the
first read's last plane.

| Between the reads | Result |
| --- | --- |
| nothing | all planes equal, picture written |
| a base shot of the last plane, or of plane 1, becomes another | stopped, the plane is named, no picture and no master |
| a base shot is gone | stopped: "decode failed", the file is named |
| a short exposure (1/3 s) of plane 10 becomes another, or is gone | stopped, the plane is named |
| a short exposure of the last plane becomes another, or is gone | goes on, rightly: the engine still holds the decoded shot, so the plane is the same |
| the shortest exposure (1/30 s) of planes 6, 9, 10 or 11 becomes another | goes on, rightly for this stack: it is never used. Exchanged before the render it gives the same master to the byte |
| a shot of the plane that is not placed is gone | goes on, rightly: nobody reads it |

So the check is of the prepared planes, not of the files. That is the right check. **A gap in the made
stacks: no test of the author's or mine has a plane that takes light from the third exposure.** The
beetle has three exposures. If the second read went wrong there, the render would stop in words and not
write a wrong picture.

A stop leaves the four-shot record beside the place of the picture, and nothing else.

**3. The first sums go first: yes.** VERIFIED by reading: `PitRead::new` takes the merge by value, makes
today's levels and the means, and lets the sums go before its own are made. The range is moved, not
copied. MEASURED, private memory at its most in each stage, 1.8 M sites, 24 planes, two runs each, the
driver's own settings (`t-mem.py`):

| Made picture | | first read | hand-over | second read | finish | after |
| --- | --- | --- | --- | --- | --- | --- |
| four shots a plane | unset | 3.63, 3.64 GB | 2.70, 2.84 | | | |
| | the form | 3.65, 3.64 | 2.72, 2.71 | 3.57, 3.56 | 3.11, 3.13 | 3.00, 3.13 |
| twelve shots a plane | unset | 4.38, 4.73 | 3.16, 3.27 | | | |
| | the form | 4.40, 4.38 | 3.34, 3.34 | 4.52, 4.60 | 3.93, 3.89 | 3.96, 3.84 |

The author's table holds. **With short exposures the second read passes the first by 0.1 to 0.2 GB,
within the spread of the first.** With one plane prepared at a time it passes it by 0.6 GB (4.0 against
4.6), so that setting saves nothing here. My stack of twelve shots uses the same shot for all three
exposures. Its companions are read and held, but nothing is fused, so the work of the fusion is not in
these figures. (Two runs of mine failed because two of my scripts wrote to one folder. They are in the
logs and say nothing of the engine.)

**4. Unset is main's bytes: yes.** MEASURED (`t-bytes.py`): two made stacks, one with short exposures
and an unplaced plane, each by the chosen pictures' switches and again with the lateral-colour preview
on. The four masters are main's with nothing taken out. The four pictures are main's once the program's
twelve-letter name is taken out, and only that is taken out, in the author's script too. The four-shot
records are equal. No file more, no file less. The scarab's window without a switch is main's
(`4cf6c546`), and with the form it is step 1's (`fba3386c`).

With the preview on and the form asked for, the log has one second read, not two. That closes condition
9.

**5. The whole path is the window's path: yes.** MEASURED (`t-whole.py`): whole renders by a recipe with
the driver's settings, that keep a place, and the place folded again by `strehl window --as-filled`,
which is what `whole.py window` does.

| Made stack | kept part | the form, whole against window | without the form (must fail) | one site beside (must fail) |
| --- | --- | --- | --- | --- |
| small, plain | whole picture | equal to the bit | 304 DN | 2059 DN |
| small, short exposures, one plane unplaced | whole picture | equal to the bit | 317 DN | 2062 DN |
| 1408 x 1280 sites | inside | 0.002 DN at most | 1192 DN | 4650 DN |
| the same, twelve shots a plane | inside | 0.002 DN at most | 1192 DN | 4650 DN |

Outside the place, at the cut edges, the kept part is up to 4361 DN off. That is as it must be, and it
is why only the place counts. The master is the same whether planes are prepared one, two or eight at a
time, by one worker or two.

**6. The refusals: closed.** MEASURED (`t-refuse.py`, `t-refuse2.py`). None wrote a picture or a master.

- By the form's own sentence, 16 tries: the card with no word at all, with `auto`, with `on` and with an
  empty word; a sensor master, a confidence map, the placement check, the guide's tones; no haze rule,
  the haze rule from size 1, no site lift, no averaging gate, two other clamps, the estimator, and the
  colour carry off. The last is seen only when the planes are counted, so it leaves the four-shot record
  behind.
- By an older sentence that comes first, 3 tries: the `n_eff` map and both other fusions.
- Not shown by me: region repair, temporal energy (not in this build) and single shots. My tries stopped
  for another reason (a missing file, the build, the placement map). By reading, the haze rule or the
  count of planes refuses them.
- They go on, rightly, and write the mask: `STREHL_GPU_FOLD=0` (it means "off"), the restoration off, no
  master asked for (the mask is then named after the picture).

**7. The restoration's noise: it need not be mended before a picture is shown.** By reading, the filter
holds no map of noise at all. It is one kernel for the whole picture, made from a few tiles in focus,
and a gate that asks one shot's noise at each sample. So where the form is noisier the filter lifts the
grain by the same factor as beside it. It does not lift it more. On an older render of the beetle the
budget that uses the noise did not even bind: "even the widest target exceeds the budget, so it is
used".

What the form itself does to the grain matters more. MEASURED on my own replay (`noise-form.py`): one
draw of noise in every plane, through both merges, all weights held, no clamp. The size of the finest
grain, form over today, where the mask is over a half:

| | share of the window | root of the mean power | median place | 90 % | 99 % |
| --- | --- | --- | --- | --- | --- |
| scarab | 49 % | 1.31 | 0.99 | 1.22 | 2.70 |
| beetle | 20 % | 1.04 | 0.99 | 1.06 | 1.36 |
| beetle, its darkest tenth | 1.3 % | 0.79 | 0.87 | 0.99 | 1.02 |

Half of the masked places are calmer than today, the dark ones clearly. **On the scarab 5 % of the
masked places have over 1.5 times today's grain, and 2.4 % over twice** (`noise-tail.py`). They are not
the dark floors: their light is 530 to 660 DN in the median. There the grain is 11 to 15 % of the light.
The clamp is left out, and it holds today's grain down in just such places, so the true ratio may be
greater. The filter adds about a quarter on top on the scarab and a half on the beetle, as it does
everywhere (its lines in older logs: noise power x1.65 on the scarab, x2.31 on the beetle, green).

So: show the picture, but look first at the rims of the scarab's glints, with the filter and in the
master without it. The gate's reason, that a merge is never noisier than one shot, is not true of this
merge. Today passes one shot's noise on 44 % of the scarab's masked sites, the form on 35 %
(approximate: the shot's noise by the numbers of the page). That is a finding on the filter, not on the
form.

**Two warnings for the real pair.** First, no made stack runs the filter: "NOT APPLIED, 0 usable tiles".
The real render will be its first run on the new light. Second, the look is worked out again from the
new light. On the small stack the form turned the ground key from "background 35.0 %" to "not applied:
the largest dark flat region is 2.81 %", and the white point from 0.572 to 0.563. If that happens on a
real picture, the ground is not black, and the two pictures differ by their look and not by the form.
Hence row 2 of the table.

**8. The planes' own noise: built as I meant.** VERIFIED by reading: the variance the merge was given
for the darkest and the brightest plane of a site, doubled for one site. My own version in `spec4.py`
moves the mask by over 0.05 on 6.5 % of the scarab's sites and 2.6 % of the beetle's. The author's
figures are the same. It judges by green alone, which is enough for a prototype and should be said on
the page. The scarab's window with it is `69b667c4`, 9.1 % of the values over 1 DN off, as the author
says.

**I would make the engine's noise the form's own, but not for this render.** The project's rule is one
injected noise model, and numbers by hand are wrong at another gain and wherever a short exposure was
fused. It mends nothing and costs the scarab a little weave (20.8 to 23.5 % of the glints). That weave
belongs to the 2 px part, which the pit lane still works on. So the pit lane should switch it together
with its next form, page first, and set the range numbers on it. A first whole render should be of the
form that was looked at.

**9. The six commands.** Read, and the third tried on made stacks (answer 5). `window` does hold the
real whole picture against the lane's place: it compares the merged light of the whole render at the
place with a fold of the kept planes. The two places are the windows' own. It speaks of the merge only,
not of the glint layer, the filter or the look. Three weak spots, none a reason to wait: it has no arm
that must fail (print the unset light's distance beside it); it stops with an error if a place was kept
twice; it does not ask that the form acted at the place.

**The peak: 33 to 34 GB is right for a stack with one kind of short exposure and too low for the
beetle.** From this project's own record (`qf-hazefloor.md`), older whole renders on the processor:

| Stack | Free at the start | Held at most | Free at least | |
| --- | --- | --- | --- | --- |
| 64 planes, one short exposure | not recorded | 33.5 GB | 10.4 GB | finished |
| 16 planes, three exposures of four shots | 45 GB | 33.5 GB, still in its first plane | 9.3 GB | stopped by the guard after 55 seconds |

The beetle is of the second kind: 2.5 s, 1/3 s and 1/30 s. That record asks for about 50 GB for another
try. DERIVED from my table by the count of sites (x8.36): 30.5 GB for four shots a plane, 37 to 40 GB
for twelve. Part of that does not grow with the picture, so it is an upper figure. The number of planes
does not matter. The scarab has one short exposure (about 80 times shorter, on all 182 planes, by an
older log), although its recipe's first line says that it has none.

So the script should ask for 45 GB free for the scarab and 50 GB for the beetle. **The scarab should go
first.** While I worked the PC had 29 to 33 GB free, so today either would have been stopped. A stop
costs time and no data.

Time, DERIVED: that older render took 5 seconds a plane. Two reads are then about 22 minutes for the
beetle and 30 for the scarab on a quiet PC. The limit of 60 minutes is enough.

The unset render of each pair is worth its time. It gives the pair the same fold, and it answers for the
first time whether the processor's file is the card's on these stacks (the beetle's chosen master is
`2880e8cc`).

### What I did not check in step 2

- Any real stack from beginning to end, the filter on the new light, the look, the real peak, any time.
- The card's fold unset. The author's three made stacks stand alone there.
- A plane that takes light from the third exposure.
- The author's tests: read, not run. No build was made.
- The beetle's and the dragonfly's windows with this program. The form with the planes' own noise was
  not compared value by value with my replay.
- The recipe route of `whole.py` on the real recipes. I read it, and used a recipe of my own on made
  stacks.

## Step 3: the form of round 4 in the engine

**Yes: step 3 may go to main behind its switch. Yes: the fix of the fault, `8a9f3ce07`, may go to main
as it is, alone or with the rest.** Nothing in the code has to change before either. Two sentences of
the record are too wide, and one line of `whole.py looks` can only ever say one thing; both are below,
and neither holds the merge.

> Independent review of `d45fa8726..80087f517` on `impl/qf-pitfit`, 2026-12-25. Program: the author's
> `strehl-s3.exe` (SHA-256 `5a1dc208`, calls itself `8a9f3ce07669`), against main's (`39a6f7324a6d`) and
> the one of step 2. No build of the engine, no whole render of a real stack, no fold on the card, no
> timing. Folds of the scarab's window and all renders of made stacks are my own, on copies; the
> beetle's folds are the author's files. Scripts and logs: `reviews/qf-pitfit/step3/`.

### What should change, and when

1. **Before the first two real renders are compared** (script, a few lines): `whole.py looks` can never
   say that two renders had one look. It compares the `gamut` and `glint layer` lines as text, and those
   hold counts and limits measured on the light, which differ between any two pictures. On the made
   stack it said DIFFERENT although the tone was the same figure for figure and the gamut's knee was off
   in both. It should judge by what is applied: black and white point within a tolerance, the ground key
   on or off, the knee on or off. Until then read its lines and not its last sentence.
2. **In the record**, "the card's fold does not pass there": true only while the card also prepares the
   planes. With `STREHL_GPU_PREP=off`, or where the card is refused the preparation (defect correction,
   lateral colour by component, a self-built flat field, another resampler), planes are prepared on the
   processor by the same loop, and the fault can come (READ in the code). That is one more reason for
   the fix, and none against it.
3. **In the line of the test**: 99 % within 0.01 DN cannot tell the two noises apart on the beetle. Two
   lines that can, on both windows I tried: no value over 1 DN off, and the mask within 0.0001 at 99 %.
   Figures under answer 2.
4. **Small, any time**: a window's `fold.json` does not say which camera `--camera` named. A wrong ISO
   is accepted and shows only as `noise_as_the_model` near 0. And `switches.toml` still owes "an
   independent review of its last change (round 4)" and names round 3 as its source. That review is on
   main now.

### 1. The fault's fix: right, the least one, and no byte can move

- **The cause is right.** READ: `values` held a `RefCell` borrow of its thread's buffers while it ran
  five rayon loops (the warp, the planes, the luma, the energies, the tiles). The planes of a batch are
  themselves items of a rayon loop (`prepare_batch`). A thread that waits in an inner loop may take the
  next plane from the outer one, and borrow again.
- **It happens.** MEASURED on that shape alone, without the engine (`step3/nested.rs`: 24 frames in a
  loop, each with inner loops over its thread's buffers, linked to the lane's own rayon): with the
  borrow 299 of 300 rounds ended in "RefCell already borrowed"; with the buffers taken 0 of 300, and
  every value the same as frame by frame alone.
- **I did not see it in the engine.** Main's program, unset, on the made stack with three exposures, 15
  renders each with 2, 4 and 16 workers: 45 went well, all with one master. So the author's "one in
  about fifteen" is not a rate to count on. It is rare there, and possible.
- **The mend is the least one.** The buffers are taken and put back: one function, one call changed. An
  error inside still puts them back, for the closure returns it as a value. A panic leaves empty ones,
  which is what a new thread has.
- **No byte can move** (ARGUED, then MEASURED). Where nothing nests, the closure gets the very buffers
  it got before. Where it nests, main ended the program, so there is no older result to differ from; the
  inner measurement gets empty buffers, as the first one on any thread does. Every field that carries
  meaning is set at the start of `values`, as before. Unset with this program is main's, answer 5.
- **No time that matters** (ARGUED, not timed): two moves of a small struct for each plane, and only
  while the restoration's plan is measured on the processor. An empty `WarpScratch` allocates nothing.
  In a nested case the inner plane's buffers are let go again.
- **The test fails without the mend.** MEASURED: the author's test over a body with main's `borrow_mut`
  panics with the same words; over the mend it passes. It tests `with_buffers`, not `values`. If
  somebody borrows in `values` again, no test will say so. That is acceptable, for the comment stands on
  the function.
- **Nowhere else.** READ, every `thread_local!` and `RefCell` of the command line program, the core, the
  card's crate and the codec. `align_cmd.rs` (`GATHER_BAND_BUFS`), `follow-smear.rs` (`SCRATCH`),
  `cfa.rs` (`ROWS`, `V2`) and `merge_cmd.rs` (`BUF`) borrow inside one band, tile, chunk or file, and
  nothing in those bodies starts a parallel loop. `cfa.rs` (`RESIDENT`) already takes and puts back, the
  same cure. The rest are set by one thread or are for tests. Locks (`Mutex`) held over a loop are
  another kind of fault, and I did not go through them all.
- It touches one file, which main has not changed since. The whole branch merges into `8662729ab`
  without a conflict (`git merge-tree`).

### 2. The engine is my form of round 4

`spec6.py`, `last6.py`, `cmp6.py`: the form as I wrote it from the page for the review of round 4, in 64
bits, before any engine had it. New here is only that the noise is a parameter. The author's `form4.py`
starts from another script of mine, with the four changes put in by the author; so this is the more
independent of the two. MEASURED, 300 px inside the cut edges:

| Mine against | scarab, 99 % within | farthest | mask, 99 % | beetle, 99 % within | farthest | mask, 99 % |
| --- | --- | --- | --- | --- | --- | --- |
| **the form, the camera's model** | **0.0006 DN** | 0.07 | 0.00000 | **0.0004 DN** | 0.03 | 0.00000 |
| `hand-noise`, 1.8 + 0.4 v | 0.0006 | 0.07 | 0.00000 | 0.0004 | 0.03 | 0.00000 |
| `once`, C taken once | 0.0006 | 0.10 | 0.00000 | 0.0004 | 0.03 | 0.00000 |
| step 2's program: must fail | 215 | 109,828 | 0.45 | 51 | 34,508 | 0.11 |
| the two noises swapped: must fail | **0.019** | 49 | 0.0003 | **0.0019, passes** | 7.4 | 0.0004 |
| mine without A | 0.11 | 122 | 0.016 | 0.030 | 99 | 0.003 |
| mine without B | 23 | 109,428 | 0.44 | 0.16 | 34,555 | 0.03 |
| mine with C once | 68 | 13,365 | 0.04 | 22 | 3,726 | 0.02 |
| mine without D's factor | 62 | 38,668 | 0.11 | 2.2 | 16,986 | 0.01 |

- Each of the four changes is in the engine, for the line fails without any one of them, on both
  windows.
- The author's figures (0.0005, 0.0004) and the admitted limit are confirmed: the 0.01 DN line cannot
  tell the two noises on the beetle. The reason is that they hardly differ there: over 0.05 DN on 0.02 %
  of the values (0.51 % on the scarab). The farthest value and the mask do tell them.

### 3. D in the engine: the engine's own variance, in both routes

- READ: `Seen::note` gives `Extremes::see` the luma and the variance of the same prepared plane that has
  just been folded, `p.var`. That is what the merge weighs with, after a rebuilt group's factor and
  after a fused short exposure's share. The model that divides it is the merge's own `noise`.
- MEASURED: from the variances kept in the window I get what `fold.json` says: 96.90 % of the scarab's
  darkest and brightest places within 1 % of the model, least 0.988; 98.2 % and 0.888 on the beetle. On
  the scarab 1 % of the places are over 83 times the model, at most 6,527. **These are the fused ones,
  and they are in the engine's mask**: without the factor the light is 62 DN off at 99 %.
- MEASURED in a whole render: on the made stack with a third exposure 81.9 % have the plain noise. The
  render's place, folded again from the kept planes, is the render to the bit, 368,640 values.
- **Memory** (READ and DERIVED): 16 bytes a site from the start of the first read, and only when the
  switch is on; it lives beside the first read's sums. At the hand-over it becomes 8 bytes, with 1 more
  for the clamp's map. For 15.05 M sites that is 0.24 GB in the first read and 0.14 in the second, whose
  sums are 5.1 GB in place of 5.0 by the count in `fold.json`. The peaks I derived for step 2 stand
  (30.5 GB for the scarab, 37 to 40 for the beetle): the first read stays the higher one. Peak of my
  fold of the scarab's window: 1.75 GB.

### 4. What I had asked after step 2: all there

| Asked | Found |
| --- | --- |
| start lines for the memory | 45 GB (scarab), 50 GB (beetle) and 40 GB of commit room, asked before the ticket, and the free memory again at the head of the queue (READ). I ran the wait by itself with made numbers (`t-wait.py`): it names the one that is short, or both, and lets go only when both are there |
| planes noted against planes merged | an assert in `PitRead`, with a test |
| a short exposure that goes between the reads | MEASURED, six cases (`t-break3.py`). A shot of 1/30 s of the plane 4, one of plane 22, a shot of 1/3 s of plane 10: each time the render stops and names plane and file. A shot put in another's place: "came out otherwise". A base shot gone: the reader names the file. Nothing is left but the record of the groups |
| light of a third exposure through both reads | MEASURED: 23 of 23 planes the same in every bit; place and render equal to the bit |
| `whole.py window` with an arm that must fail | MEASURED on a kept place of my own render: the form 0 of 368,640 values off; without it 266,044 off, by up to 22,750 DN; the mask at work on 38 %. It exits 1 with a plain sentence where no place is kept |
| `looks` | works, but for its last sentence: point 1 above. With one render missing it says so |

One thing beside the lane, which is main's: a short shot that goes away **before** its plane is first
read is left out, and the log does not say so. Both reads then agree and the render ends well (MEASURED,
one made stack).

### 5. Unset is main, with the final program

MEASURED. The scarab's window: `4cf6c546` with no switch, `cc9cb51a` with the haze rule, both main's;
the form `2c4d5d02`, the author's hash. Two made stacks, three exposures and plain, each by the recipe's
switches and with the lateral colour's preview: master, picture and the record of the groups are main's
in all four pairs, but for the build's name in the picture's file. By a recipe file (the stack with
three exposures): the same master as by the switches. With the form both differ, as they must, and the
preview is read once.

An older window without `--camera` is refused with a sentence that says what to do; `ILCE-7CR` without
an ISO too.

### 6. The clamp's figure is mine, with a better spread

MEASURED on my own form, green, where the form acts by over a half and the least plane is over 40 DN:

| Under the least plane by over six spreads | scarab, now (today) | beetle, now (today) |
| --- | --- | --- |
| as I had it: spread by hand, 300 px off the edges | 12.5 % (46.0) | 4.2 % (23.1) |
| spread with the plane's own noise, 300 px off the edges | **12.4 % (45.9)** | **4.2 % (23.1)** |
| the same over the whole window | 11.63 % (43.47) | 4.28 % (20.99) |
| what the engine tells (`written_by_clamp`) | 11.63 % (43.47) | 4.28 % (20.99) |

So 12.4 against my 12.5 is the noise of the plane in place of the hand's line, which is the better
measure. The figure in `fold.json` and in `<master>.pits.json` has no edge cut off, so it is not the one
in the record's table. The dragonfly's 15.9 % I did not repeat.

### What I did not check in step 3

- A whole render of a real stack, the restoration filter on this light, any fold on the card, any time.
- The dragonfly and the planted windows, the reviewers' lines run again on the engine's folds
  (`judge4.sh`, `lines4.sh`), the blind sheet, the crops by eye. The engine's light is my form's to
  0.0006 DN, so what I said of round 4's looks holds for it.
- The lane's test suites: I ran its programs, not `cargo test`. The new test of the fault I ran by hand,
  outside the crate.
- `whole.py --check` and the real recipes, for they look up the owner's stacks. I read that part.
- The fault inside the engine itself: I have the shape alone, and 45 renders in which it did not come.

### Step 3, corrections

**Yes: `600d025a4` may go to main as it is, for nothing in the engine has to change. One thing must be
mended in a script, before the first real pair is rendered: `whole.py looks` ends in an error on any
render whose tone line names a highlight shoulder, and real renders of a capture with a marked subject
do.**

> Read: `f8620869d..600d025a4` on `impl/qf-pitfit`, 15 files. Program: the author's `strehl-s4.exe`
> (SHA-256 `8d3e310f`, calls itself `b7f9750a40c3`). Scripts: `t-early.py`, `t-bytes4.py`,
> `nested-slots.rs` in `reviews/qf-pitfit/step3/`.

**What everybody gets, `highlight-fusion.rs`**

- **It changes no pixel and no choice of exposures.** READ: `missing_line` only makes text; the table of
  companions goes back untouched; the reason of an unread rung is the same string as before. MEASURED on
  the made stack with three exposures, by main's program, step 3's and this one: one shot of 1/30 s gone
  at the start, ten of them, one of 1/3 s, and one gone while the render runs. Each time all three
  programs give the same master. On the whole stack, unset, master, picture and group record are main's,
  with and without the colour preview.
- **Nobody expects one line.** READ: the desktop keeps a `highlights` line only if it holds " planes
  fused", the bench reads the same words by a pattern, and the banner had second lines before (the
  ladder, the journal). Both new lines are passed over. So the desktop does not show them either; that
  is a choice for later.
- **The lock cannot wait in the way of the fault.** `note_unread` holds the account of the render while
  it looks for four files and writes one line. No parallel loop and no other lock of the engine is taken
  inside, and the rungs are read in a plain loop. `note_refused` has done the same for long.
- **The tests fail without the change.** MEASURED by hand for the whole render: main and step 3's
  program say nothing in all four cases, this one names the plane and the shot in each. READ for the
  test of the words.
- Small: "1 recorded short exposures" is poor English. With the ladder switched off, an older group that
  would not have been used anyway may be told as left out.

**`whole.py looks`.** I accept the tolerances: 1 % at white is about one step of 255 there, 0.0003 of
white is one step at black, and both were set before a real pair. The fault: the pattern takes the
contrast up to the next space, so `contrast 0.55, highlight shoulder from 0.80` gives "0.55," and
`float` refuses it (MEASURED with the function alone). Kept logs of the green scarab in this repository
have that line. In `form` it would come after the picture is safely written, but the command would end
with an error. The mend: read the figure without the comma, and judge the shoulder and the body's
placing too, for they are part of the look.

**The rest.** The two new lines of `form4.py` are the ones I asked for, and rightly set. `pits.camera`
is right, null for `hand-noise` (READ, and in the author's kept folds). The sentence on the fault is
right, and the narrowing too (DERIVED again): 4 GiB at 128 bytes a site gives 2 for 15.05 M sites; half
of that is one batch, so one plane at a time; two at a time need a figure of 4, which is 8.39 M sites or
33.5 megapixels, or the variable set by hand.

**The slots that could stand still.** A real fault by its shape, and a very small risk in the product as
it is.

- Where the product meets it is the restoration's reference frames, four at once. Each of the four is a
  loop that takes frame after frame, and they start on a pool that has just gone idle. Once four threads
  have them, no group is left for a waiting thread to begin (ARGUED). The processor's preparation on
  small pictures is the likelier place, for there the fold keeps the pool busy, and it is where the
  first fault was seen.
- **The proposed cure is not enough.** A thread that holds no slot may be in the middle of a piece of
  the holder's loop when it begins the next group and waits; then the holder waits for that piece.
  MEASURED on the author's shape, 16 threads and 24 groups at once: as it is, 4 of 10 runs did not end;
  with "who holds one does not wait" none of 10 with two slots, but **2 of 5 with one slot**, where one
  such meeting is enough. With two slots it needs two.
- **The right small cure: a thread of the pool never waits for a slot; only plain threads do.** That is
  the rule `load` in `highlight-fusion.rs` already has (`may_wait`). In the same trials it always ended.
  Its price is memory: up to four groups at once in the reference frames in place of two, each with a
  copy of its shots. Measure that peak on a full picture first. It is a task of its own and holds
  nothing here.

Not checked: the card, the test suites, a real log of the two pictures, the dragonfly by the new lines
(the author's replay stopped there too), the slots in the engine itself.
